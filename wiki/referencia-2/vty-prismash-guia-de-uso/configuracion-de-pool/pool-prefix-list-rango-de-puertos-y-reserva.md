# Pool: prefix-list, rango de puertos y reserva

Los lados dados por prefix-list, el rango de puertos de un suscriptor, el bloque de reserva y dónde quedan los bloques extra. Esta página forma parte de [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA).

# Lados definidos por prefix-list

Un lado del pool puede venir de una `ip prefix-list` en lugar de prefijos escritos: la misma lista del enrutamiento, con `seq`, `permit`/`deny`, `ge`/`le` y una descripción por entrada.

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `prefix-list-inside <lista>` | `<prefix-list>` | los suscriptores: el origen que coincide con un `permit` se traduce; el origen que coincide con un `deny` **sale sin NAT**, con su propia dirección; el origen que no coincide con nada no es de este pool |
| `prefix-list-outside <lista>` | `<prefix-list>` | las direcciones públicas: los `permit` **menos** los `deny` |

Cada lado es **uno u otro**: `prefix-inside` o `prefix-list-inside`, `prefix-outside` o `prefix-list-outside`. El `commit` rechaza un pool con los dos en el mismo lado e indica qué pool y qué lado.

```
prisma# [edit] ip prefix-list CGN-IN seq 5 deny 100.64.1.0/24 description "faixa de gerência"
prisma# [edit] ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
prisma# [edit] ip prefix-list CGN-OUT seq 5 deny 203.0.113.129/32
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/28
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-list-inside CGN-IN
prisma# [edit nat / cgnat / pool residencial] prefix-list-outside CGN-OUT
```

Con esto el pool traduce `100.64.0.0/24` y `100.64.2.0/23`, deja pasar `100.64.1.0/24` sin traducción, y usa las quince direcciones de `203.0.113.128/28` que quedan quitando la `.129`.

**Cómo una lista se convierte en un conjunto de direcciones.** En el enrutamiento, una entrada coincide con una **ruta** por la longitud: `permit 203.0.113.128/28` coincide solo con la ruta `/28`. Un pool lee la misma lista como **direcciones**, y por eso aquí la regla es otra:

* una entrada sin `ge` ni `le` cubre **todas** las direcciones del prefijo;
* con `ge` o `le`, cada dirección cuenta como un `/32`, y la entrada cubre el prefijo cuando 32 está en la ventana; `le 32` o un `ge` solo cubren todo;
* una entrada cuya ventana deja fuera el `/32` (`le 24`, por ejemplo) no coincide con ninguna dirección, y el `commit` rechaza el pool que usa la lista, nombrando la entrada.

Vale la primera entrada que coincida, en el orden del `seq`, como en el enrutamiento. Donde la misma lista la usa un vecino BGP o una route-map, sigue valiendo según la regla de rutas: solo el pool la lee como direcciones.

**Lo que el** `**commit**` **rechaza:** una lista que no existe o que no tiene entradas; una entrada que no coincide con ninguna dirección; una `prefix-list-inside` que no traduce a nadie; un `deny` en la `prefix-list-outside` que deja el pool **sin dirección pública**; un `deny` de origen que otro pool traduce (el origen es de un pool o sale sin traducción, no las dos cosas); y una lista que se despliega en más de 255 prefijos, el máximo que recibe el dataplane en un mensaje. Un pool NAT64 no acepta prefix-list.

**Cambiar la lista vuelve a aplicar el pool.** El conjunto que da la lista es el mapeo: si cambia, el pool se reconstruye en el `commit`, como si se hubiera vuelto a escribir el prefijo, y, en un pool determinístico, eso remapea suscriptores. `show configuration compare` muestra la línea de la lista que cambió y, debajo del pool, lo que pasa a traducir, en líneas `!`:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Solo el nombre de la lista y lo que deja fuera (los orígenes sin traducción, los públicos excluidos) cambian **sin reconstruir**; cambiar la lista por otra que da las mismas direcciones no tira a nadie.

**Mover entradas, como en Junos.** `ip prefix-list <lista> insert seq <n> before|after seq <m>` mueve la entrada `n` antes o después de la `m`; si no hay un número libre entre las dos, toda la lista se renumera de 10 en 10 en el nuevo orden, y el equipo lo advierte. `ip prefix-list <lista> resequence` renumera de 10 en 10. La descripción de cada entrada va con ella.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**La descripción por entrada** la guarda el propio equipo (el enrutamiento solo tiene descripción para la lista completa) y aparece en `show configuration` al final de la línea de la entrada. Una entrada con descripción necesita `seq`; si se escribe sin él, el equipo le asigna el `seq` que le daría el enrutamiento.

**Lo que el pool usa en realidad:** `show cgnat pool <nombre>` muestra las líneas del dataplane para el pool y, debajo, cada lado con su origen (`prefix-list CGN-IN` o `typed`), lo que traduce (`translated`, `public`) y lo que las listas dejaron fuera (`untranslated`, `excluded`). El trail con fecha (`show cgnat history`) registra los mismos conjuntos y los nombres de las listas, para que un mapeo determinístico pueda recalcularse sabiendo qué direcciones quedaron fuera.

```
prisma> show cgnat pool <nombre>
```

## Los dos extremos de `ports` se verifican en el momento, y el rango en el `commit`

Un puerto es un número de 16 bits en ambos lados: si se aceptara `ports 70000 80000`, lo que llegaría al dataplane sería `4464-14464`, y a partir de ahí ningún rechazo podría nombrar los 70000: el número ya no existiría. Así que cada extremo se rechaza donde usted lo escribe, y el rechazo indica **cuál de los dos**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Algo que no es un número responde por extenso, porque la acción es otra: no se trata de elegir otro valor, sino de escribir un número:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Dos puertos legítimos en el orden equivocado son un rechazo diferente, y a propósito: el rango no es lo que está mal ahí.

```
error: invalid argument: ports 9000 100: the max is below the min
```

La tercera cosa que puede estar mal solo aparece en el `commit`, y no en la línea: un rango demasiado estrecho para que quepa **un bloque**. Depende del `block-size`, que usted puede escribir después del `ports`; verificarlo en la línea rechazaría un orden de edición legítimo. Así que la pregunta se hace una vez, con el pool terminado:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

Las dos sentencias salen completas, cada una en su línea, por el mismo motivo de siempre: es una de ellas la que usted va a editar, y las dos contienen números que usted va a comparar.

# El rango de puertos que puede llegar a tener un suscriptor

`block-size` y `max-blocks` juntos **ya son un rango**, y así es como un pool atiende al mismo tiempo a un medidor inteligente y a un hogar de uso intensivo:

```
block-size 64
max-blocks 8
```

Un suscriptor **empieza con 64 puertos**. Solo recibe un segundo bloque cuando llena el primero, y solo entonces un tercero, hasta 8 bloques, 512 puertos. El medidor nunca pide el segundo y le cuesta 64 puertos al pool; el hogar de uso intensivo llega a los 512 por sí solo, sin que nadie configure nada para él.

`show cgnat pool` muestra el rango en puertos, que es la unidad en la que se vende:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

## Una primera asignación mayor que el escalón

En un pool `mode bpa`, la primera asignación puede ser mayor que el escalón en el que crece el suscriptor. Para empezar con 512 puertos y crecer de 256 en 256, hasta 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```

El bloque es de 256 puertos, y ese es el escalón. `initial-allocation 512` hace que el suscriptor nuevo reciba **dos** bloques ya en el primer paquete. De ahí en adelante gana un bloque de 256 cada vez que llena los que tiene, hasta los 10 bloques del `max-blocks`. `show cgnat pool` muestra el rango a partir de la primera asignación:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

El `commit` rechaza tres cosas, porque en ninguna de ellas el número haría lo que dice:

* **puertos que no completan un número entero de bloques** (`initial-allocation 300` con `block-size 256`);
* **más de lo que permite el** `**max-blocks**` (`initial-allocation 4096` con 10 bloques de 256);
* **un pool** `**mode deterministic**`, en el que el primer bloque del suscriptor es el de la fórmula.

Cada bloque de la primera asignación se convierte en un registro propio en el log de bloques, exactamente como si se hubiera entregado uno por vez. Cambiar `initial-allocation` vale para los **próximos** suscriptores nuevos y no afecta a quien ya tiene bloques, por eso se aplica sin reconstruir, sin tirar sesiones.

Un suscriptor que se queda sin ninguna sesión y vuelve antes de que se libere su bloque recibe de vuelta el mismo primer bloque, y crece desde ahí por los escalones normales. La primera asignación completa es para quien llega sin ningún bloque.

El precio de un bloque pequeño es el **volumen de registros**: cada bloque entregado a un suscriptor se convierte en un registro propio en el log de bloques. Un hogar que llega a 8 bloques genera 8 registros; con `block-size 512` y un solo bloque, genera 1. Elija el bloque más pequeño que todavía deje a la mayoría de los suscriptores dentro de **un** bloque, y use `max-blocks` para la minoría que necesita más.

# El bloque de reserva de un pool determinístico

En un pool `mode deterministic` **no existen bloques de sobra**: la fórmula entrega todos los bloques a algún suscriptor. A quien llena su bloque se le corta el servicio (la internet del cliente se detiene con el equipo sano) porque cualquier bloque entregado como extra sería el bloque de otra persona, y su mapeo se rompería en silencio.

`reserve <n>` guarda **n bloques de cada dirección pública** fuera de la fórmula. Esos, y solo esos, son los bloques que un pool determinístico tiene para dar.

```
reserve 1
```

La cuenta cambia con ello, y ese es el precio:

```
bloques por dirección      = puertos por dirección / block-size
bloques que usa la fórmula = bloques por dirección - reserve
capacidad                  = direcciones públicas x bloques que usa la fórmula
```

`show cgnat pool` muestra las dos cuentas lado a lado, y la capacidad ya viene descontada:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

Cada bloque entregado de la reserva se convierte en **un registro propio** en el log de bloques, y su devolución también. Es lo único que el modo determinístico registra por suscriptor, y tiene que ser así: es el único bloque que la fórmula no produce, así que la configuración con fecha no responde por él por sí sola.

`show cgnat blocks` muestra la reserva y cuenta los rechazos:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

Ese conteo es **independiente** de que un suscriptor alcance el `max-blocks`, porque la acción es otra: contra uno, aumentar la reserva o agregar direcciones públicas; contra el otro, aumentar el límite por suscriptor.

Tres cosas que conviene saber antes de elegir el número:

* **Una reserva menor que el número de workers deja workers sin nada.** El equipo lo advierte al crear el pool y crea el pool de todas formas: rechazarlo haría que un pool aceptado hoy no arrancara después de que la máquina gane workers, lo que tira a todo el mundo.
* **El equipo prefiere un bloque de la propia dirección pública del suscriptor**, para que quien está del otro lado siga viendo un solo host. Es una preferencia, no una garantía: si no hay uno libre en la porción de ese worker, entrega otro en lugar de rechazar.
* `**reserve**` **no vale en** `**mode bpa**` y allí se rechaza. Un pool dinámico ya tiene bloques de sobra (la lista de libres es exactamente de donde sale el bloque extra), así que una reserva quitaría bloques de la misma lista de donde provienen.

# Dónde quedan los bloques extra de un suscriptor

`block-stride <n>` decide la distancia entre los bloques que retiene un mismo suscriptor. Solo vale en `mode bpa`: en un pool determinístico el bloque extra viene de la reserva, que es un conjunto aparte, y la distancia no se le aplica; el `commit` rechaza la combinación, en lugar de guardar un ajuste que nunca tendría efecto; la frase está en [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3).

| Valor | Qué sucede |
|-------|------------|
| `0` (predeterminado) | el bloque extra va adonde el pool tenga uno libre: el comportamiento de siempre |
| `1`   | los bloques quedan **contiguos**: el segundo empieza donde termina el primero |
| `n`   | los bloques quedan separados `n × block-size` puertos, en la misma dirección pública |

**Contiguo (**`**1**`**)** deja al suscriptor con un rango continuo de puertos. Es la opción para quien atiende órdenes judiciales e investigaciones: un rango en lugar de varios, y el técnico que revisa un horario no necesita cruzar tres intervalos separados.

**Separado (**`**n**` **mayor)** distribuye al suscriptor por el rango de puertos de su propia dirección pública. Es la opción para quien quiere que observar un intervalo de puertos desde afuera revele lo mínimo posible sobre un cliente.

Ninguna de las dos es obviamente correcta; por eso es un ajuste, y por eso el valor predeterminado es el comportamiento antiguo: una configuración escrita antes de que existiera el `stride` se comporta igual cuando el equipo pasa a ejecutar una versión nueva.


:::info
**El** `**stride**` **nunca le cuesta tráfico a un cliente.** Si el bloque al que apunta la distancia ya lo tiene otro suscriptor, o si el suscriptor está al final del rango de puertos de su dirección pública, el equipo entrega **cualquier otro bloque** en lugar de rechazar. El cliente sigue funcionando; lo único que cambia es dónde cayó el bloque.

:::

`show cgnat blocks` cuenta los dos casos, y es donde se verifica si el ajuste está realmente vigente:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Solo ceros en la primera columna con números en la segunda significa que la distancia elegida **no cabe** en este equipo. Eso sucede cuando la máquina funciona con varios workers: los bloques se dividen entre ellos, y un suscriptor solo puede recibir bloques de la porción de su propio worker. El equipo lo advierte en el momento en que se crea el pool e indica qué distancia sirve:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

Son **tres** líneas, y el dataplane las escribe completas: la primera supera las 170 columnas y la última las 100, así que en una consola de 80 es el terminal el que las corta. Quien busque la frase completa en pantalla debe buscar su comienzo, no una línea que termina donde termina su ventana.

Es una advertencia y no un rechazo a propósito: el número de workers es un ajuste de inicialización, y una configuración rechazada por su causa dejaría el pool **sin arrancar** después de un reinicio, lo que tira a todo el mundo, para atender una preferencia de orden.

# Ver también

* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — la página que reúne este tema
