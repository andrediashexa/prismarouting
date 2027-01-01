# Pool: lados dados por prefix-list

Esta página muestra cómo un lado del pool puede venir de una `ip prefix-list` en lugar de prefijos escritos. Sirve para quien quiere sacar rangos del pool (la gestión, una dirección pública reservada) sin partir el prefijo en pedazos.


:::info
**En pocas palabras:** use `prefix-list-inside` y `prefix-list-outside`. En el lado de adentro, `permit` se traduce y `deny` sale **sin NAT**. En el lado de afuera, las direcciones públicas son los `permit` menos los `deny`. Cambiar la lista puede reconstruir el pool.

:::

Una **prefix-list** es la misma lista del enrutamiento, con `seq` (el número de la entrada), `permit`/`deny`, `ge`/`le` y una descripción por entrada.

# Ejemplo completo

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

Con esto, el pool:

* traduce `100.64.0.0/24` y `100.64.2.0/23`;
* deja pasar `100.64.1.0/24` sin traducción;
* usa las quince direcciones de `203.0.113.128/28` que quedan al quitar la `.129`.

# Los comandos

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `prefix-list-inside <lista>` | `<prefix-list>` | los suscriptores: el origen que coincide con un `permit` se traduce; el origen que coincide con un `deny` **sale sin NAT**, con su propia dirección; el origen que no coincide con nada no es de este pool |
| `prefix-list-outside <lista>` | `<prefix-list>` | las direcciones públicas: los `permit` **menos** los `deny` |

Cada lado es **uno u otro**: `prefix-inside` o `prefix-list-inside`, `prefix-outside` o `prefix-list-outside`. El `commit` rechaza un pool con los dos en el mismo lado y dice qué pool y qué lado. Un pool NAT64 no acepta prefix-list.

# Cómo una lista se convierte en un conjunto de direcciones

En el enrutamiento, una entrada coincide con una **ruta** por su longitud: `permit 203.0.113.128/28` coincide solo con la ruta `/28`. Un pool lee la misma lista como **direcciones**, y por eso aquí la regla es otra:

* una entrada sin `ge` ni `le` cubre **todas** las direcciones del prefijo;
* con `ge` o `le`, cada dirección cuenta como un `/32`, y la entrada cubre el prefijo cuando 32 está en la ventana — `le 32` o un `ge` solo cubren todo;
* una entrada cuya ventana deja fuera el `/32` (`le 24`, por ejemplo) no coincide con ninguna dirección, y el `commit` rechaza el pool que usa la lista, nombrando la entrada.

Vale la primera entrada que coincida, en el orden del `seq`, como en el enrutamiento. Donde la misma lista la usa un vecino BGP o una route-map, sigue valiendo por la regla de rutas: solo el pool la lee como direcciones.

# Lo que el `commit` rechaza

* una lista que no existe o que no tiene entradas;
* una entrada que no coincide con ninguna dirección;
* una `prefix-list-inside` que no traduce a nadie;
* un `deny` en la `prefix-list-outside` que deja el pool **sin dirección pública**;
* un `deny` de origen que otro pool traduce (el origen es de un pool o sale sin traducción, no las dos cosas);
* una lista que se despliega en más de 255 prefijos, el máximo que el dataplane recibe en un mensaje.

# Cambiar la lista reaplica el pool

El conjunto que da la lista es el mapeo. Si cambia, el pool se reconstruye en el `commit`, como si el prefijo se hubiera escrito de nuevo — y, en un pool determinístico, eso remapea suscriptores.

El `show configuration compare` muestra la línea de la lista que cambió y, debajo del pool, lo que pasa a traducir, en líneas `!`:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Cambian **en el lugar**, sin tirar a nadie: solo el nombre de la lista y lo que deja fuera (los orígenes sin traducción, los públicos excluidos). Cambiar la lista por otra que da las mismas direcciones no tira a nadie.

# Mover y renumerar entradas

| Comando | Qué hace |
|---------|----------|
| `ip prefix-list <lista> insert seq <n> before\|after seq <m>` | mueve la entrada `n` antes o después de la `m`, como en Junos; si no hay un número libre entre las dos, toda la lista se renumera de 10 en 10 en el nuevo orden, y el equipo avisa |
| `ip prefix-list <lista> resequence` | renumera de 10 en 10 |

La descripción de cada entrada se mueve con ella.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**La descripción por entrada** la guarda el propio equipo — el enrutamiento solo tiene descripción para la lista completa — y aparece en el `show configuration` al final de la línea de la entrada. Una entrada con descripción necesita `seq`; si se escribe sin él, el equipo le da el `seq` que le daría el enrutamiento.

# Cómo saber si salió bien

```
prisma> show cgnat pool <nombre>
```

La pantalla muestra las líneas del dataplane para el pool y, debajo, cada lado con su origen (`prefix-list CGN-IN` o `typed`), lo que traduce (`translated`, `public`) y lo que las listas dejaron fuera (`untranslated`, `excluded`).

El historial con fecha (`show cgnat history`) registra los mismos conjuntos y los nombres de las listas. Así un mapeo determinístico puede recalcularse sabiendo qué direcciones quedaron fuera.

# Próximo paso

* [Pool: el rango de puertos (`ports`)](/s/wiki-es/doc/pool-el-rango-de-puertos-ports-MEkgxaQPr9)
