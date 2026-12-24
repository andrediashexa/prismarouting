# Qué rechaza commit, y qué hacer

Los rechazos de `commit`, uno por uno. Esta página forma parte de [commit, rollback y save](/s/wiki/doc/commit-rollback-y-save-6sAWJkXNO3).

## Lo que el `commit` rechaza, y qué hacer

Rechazar es lo más fuerte que hace este equipo: conoce el estado del equipo y el cambio al mismo tiempo, y hay casos en los que aplicar significa perder el equipo.

En los rechazos de esta sección **no se aplica nada** - la candidata queda como está y usted sigue en la sesión. Todos se deciden antes de que el equipo toque cualquier cosa.

Hay **dos** mensajes que no funcionan así, y están más abajo: el de lectura de vuelta del enrutamiento y el del enrutamiento que no cambió nada. Los dos se descubren después de que el enrutamiento ya recibió la configuración, y en ellos el resto del commit está aplicado. Antes de salir de un error creyendo que el equipo está intacto, lea el mensaje: dice cuál de los casos tiene en pantalla.

Los mensajes aparecen en inglés, porque es lo que imprime el equipo. Están aquí para que usted encuentre el suyo.

### `this change locks everybody out`

Después de este cambio ninguna cuenta entraría por SSH: o ninguna tiene clave autorizada, o la autenticación por contraseña quedaría deshabilitada para todas las que tienen contraseña. Dé una clave a alguna cuenta, o vuelva a permitir contraseña para una que la tenga.

### `this change leaves nobody able to configure the box`

Alguien todavía entra, pero nadie que entre tiene el rol de administrador. Un operador de CGNAT no concede roles, así que la vuelta sería por un shell de root que tal vez nadie tenga. Dé `role administrator` a otra cuenta antes, o permita root por SSH.

### `cgnat logging enable: UDP export has no collector`

El log está habilitado y no hay adónde enviarlo. Un equipo en ese estado parece registrar todo y no entrega nada - y el registro es justamente lo que necesita existir un año después. Agregue `logging udp <colector> src <origen>` dentro de `nat` > `cgnat`, o exporte por TCP con `logging tcp <colector>`, en el mismo nivel.

Vale la pena notar dónde se rechaza esto: **aquí**, y no en el dataplane. Rechazado allá, el resto del cambio ya se habría aplicado.

### `routing is configured and FRR is not answering`

Hay configuración de enrutamiento en la candidata y el enrutamiento no responde. Aplicar ahora significaría perder silenciosamente todo lo que es de enrutamiento. El rechazo viene en tres líneas, y la segunda y la tercera dicen dónde **no** mirar:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

La configuración no es el problema. Un daemon que no está levantado no rechaza nada, no responde nada y no deja ningún log en la candidata - quien vaya a buscar el error en la configuración va a buscar mucho tiempo.

### `pool '<nombre>': no prefix-inside` / `no prefix-outside`

Un pool sin uno de los dos lados no traduce nada. No es un ajuste que se completa después: un pool así aceptado sería un pool que existe y no sirve. El rechazo dice cuál de los dos falta y muestra la instrucción que lo completa:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

Son los **prefijos del pool** - quién llega (`prefix-inside`) y a dónde se traduce (`prefix-outside`) -, no el rol de la interfaz (`interface <nombre> inside|outside`), que es otra cosa. Hasta la versión 0.148.2 el mensaje decía `inside and outside required`.

### `pool '<nombre>' would be refused`

El dataplane miró la definición completa - tamaño de bloque, superposición de prefijo, capacidad, y si el rango público choca con una dirección local - y dijo que no. La línea siguiente trae su motivo, en sus propias palabras.

### `block-stride applies to bpa pools only, not to pool <nombre>`

El `block-stride` indica a qué distancia queda el **segundo** bloque de un suscriptor que llenó el primero, contada a lo largo de los bloques **mapeados** de su dirección pública. En un pool `deterministic` el bloque adicional no sale de ahí: sale de la **reserva**, que es un conjunto aparte con su propia regla de elección - un bloque libre de la reserva en la propia dirección del suscriptor, si la porción de ese worker tiene uno; si no, cualquier bloque libre que la porción de ese worker tenga en la reserva, en cualquier dirección, como describe la página de [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA). Ese camino nunca pasa por los bloques mapeados, y por eso el `block-stride` nunca se lee ahí - en ningún tamaño, y en ninguna máquina.

El rechazo muestra las dos líneas en conflicto, el `mode` y el `block-stride`, porque cualquiera de las dos lo resuelve y cuál cambiar es decisión suya: quite el `block-stride`, o ponga el pool en `mode bpa`.

Es la misma simetría de la `reserve`, que solo existe en pool determinístico: cada uno de los dos ajustes pertenece a un solo modo, y el equipo prefiere decirlo antes que guardar un ajuste que nunca tendría efecto. Un pool que **era** dinámico, tenía `block-stride` y pasa a `deterministic` cae exactamente aquí - y ese es el momento de enterarse de lo que está perdiendo, no meses después, mirando una pantalla que promete una distribución que el equipo no hace.

**Un archivo guardado por una versión anterior** puede tener los dos en el mismo pool, porque la combinación se aceptaba y el `block-stride` simplemente nunca tenía efecto ahí. En el arranque el equipo **no rechaza** ese archivo: levanta el pool sin el `block-stride`, exactamente como ya funcionaba, y deja en el log de arranque la línea `note: block-stride <n> dropped from pool <nombre>`. El próximo `save` graba el archivo sin la línea. Un `rollback` a una revisión que todavía tiene los dos carga la revisión en la candidata y no aplica nada, como cualquier `rollback`; es el `commit` siguiente el que cae en el rechazo de arriba. En un equipo que arrancó por ese camino el pool ya está funcionando **sin** el `block-stride`, así que lo que ese `commit` rechaza es la línea agregada a un pool que se queda donde está - y no un pool nuevo. La diferencia entre el arranque y el prompt es deliberada: en el arranque nadie está mirando, y un equipo que arranca sin ningún pool por culpa de un ajuste que nunca tuvo efecto es un precio que nadie pidió pagar.

### `this box has no interface <nombre>` y `interface <nombre>: this box has no such interface`

Un statement nombra una interfaz que no existe aquí. La primera forma viene de una línea de enrutamiento o de CGNAT que apunta a ella; la segunda, de entrar a un bloque `interface` que el equipo no tiene. `show interface` lista los nombres que tiene, y de ahí debe salir el nombre - inventar uno es como empieza el problema.

**En el arranque es diferente: una placa que desapareció no tira el resto.** Si el archivo guardado menciona una placa que el dataplane no tiene cuando el equipo arranca - un módulo SFP que el driver rechazó, una placa retirada del servidor -, el equipo aplica todo lo que no depende de ella y deja afuera solo lo que depende: el bloque de la propia placa, sus subinterfaces, un bundle que quedó sin ningún miembro, un `track` de VRRP en ella, el bloque de FRR y cualquier línea de enrutamiento que la mencione. La gestión, las rutas y los otros pools arrancan normalmente. La consola y el journal advierten con `warning: this box does not have: <placa>`, y lo que quedó afuera aparece en:

```
show configuration pending
```

Mientras haya algo pendiente, el `save` se rechaza (`save: refused, nothing was written`): la configuración en uso está sin las líneas de la placa, y grabar sería la forma en que el archivo las perdería. Cuando la placa aparece, el equipo aplica solo lo que esperaba por ella - lo mismo que haría un arranque con la placa. Si alguien hizo `commit` después del arranque, no sobrescribe con el archivo: advierte una vez y deja la decisión en sus manos. Para renunciar a lo pendiente y volver a poder grabar:

```
clear configuration pending
```

Por la API, el servicio de health `prisma.v1.Configuration` queda `NOT_SERVING` mientras haya algo pendiente.

### `a bundle member this box does not have`, `a port in two bundles` y `a bundle member with config of its own`

Los tres rechazos de un bundle LACP (`interface ae<n>`), cada uno con el nombre del puerto al final:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

El primero es un `member` con un puerto que el dataplane no tiene, casi siempre un error de tipeo. El segundo es el mismo puerto en dos bundles: un puerto solo puede pertenecer a uno. El tercero es un miembro con dirección o lado de CGNAT propio. Un miembro no reenvía por sí solo, así que esa configuración va en el `ae<n>`, no en el puerto. Quite la configuración del puerto y póngala en el bundle.

### `this next hop is on no connected network: <próximo salto>`

Una ruta estática cuyo próximo salto no está en ninguna red conectada de este equipo. Se aceptaría y nunca reenviaría nada, porque no hay interfaz por donde alcanzar esa dirección. Revise la dirección, o configure la interfaz que debería llevarla.

### `cannot reach the dataplane: <motivo>`

La VTY no logró hablar con el dataplane, así que no puede ni aplicar ni verificar. No es un rechazo sobre su cambio: es el equipo diciendo que la mitad de él no está respondiendo. `show version` dice qué servicios están levantados.

### `FRR accepted <n> statement(s) of this commit and did not keep them`

**Este es el rechazo diferente.** No se decide antes de aplicar: el equipo entregó la configuración al enrutamiento, leyó de vuelta lo que este guardó, y descubrió que una parte no está ahí. El descubrimiento solo existe después de aplicar.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```

Lea la segunda frase con cuidado, porque contradice lo que vale para todos los demás rechazos: **no se deshizo nada, y el resto del commit está vigente**. El CGNAT y la configuración del propio equipo están aplicados. Quien salga de aquí creyendo que el equipo está como estaba va a diagnosticar el equipo equivocado.

`rollback 1` es la vuelta: carga la revisión anterior en la candidata, y usted la aplica con `commit` como cualquier otra.

Las sentencias rechazadas aparecen una por línea, con el bloque al que pertenecen. Las marcadas con `<- not checked` son las que este equipo pasó sin leer: no tienen gramática aquí, fueron al enrutamiento palabra por palabra, y son las que el enrutamiento tiene más probabilidad de haber descartado.

La última frase es qué hacer a continuación. Las dos configuraciones divergieron, y hay un comando para leer cada una: `show configuration` muestra la de este equipo.

### `the routing half of this commit reached FRR and changed nothing`

La hermana de la anterior, y también descubierta **después** de aplicar: el CGNAT y la configuración del propio equipo están vigentes, y ninguna de las sentencias nuevas de enrutamiento tomó efecto. El equipo lista hasta cinco de ellas y dice las dos causas probables:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

La causa común es un daemon de enrutamiento detenido — `show version` dice cuáles están levantados. La otra es inofensiva: sentencias que repiten el valor por defecto del propio enrutamiento, que este no guarda. En los dos casos el equipo no escribe `commit complete`, porque esa es la frase sobre la cual se construye todo diagnóstico posterior.

### Y las dos que no son rechazo, sino pedido explícito

`commit remap` y `commit cutoff` existen porque re-mapear suscriptores y retirar el prefijo que lleva su sesión son las dos peores cosas que se pueden hacer aquí sin querer. Están descritas arriba, y la diferencia es que esos cambios **pueden** hacerse: lo que no pueden es hacerse por accidente.

Son palabras diferentes a propósito: una mueve a los suscriptores, la otra cuesta la sesión en la que usted está escribiendo, y quien reconoció una no fue advertido de la otra.

# Ver también

* [commit, rollback y save](/s/wiki/doc/commit-rollback-y-save-6sAWJkXNO3) — la página que reúne este tema
