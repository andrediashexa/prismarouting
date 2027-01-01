# commit remap y commit diverge: cambios que mueven suscriptores

Esta página explica los dos bloqueos del `commit` ligados al mapeo de suscriptores: `commit remap` (el cambio mueve a quien ya está conectado) y `commit diverge` (el cambio deja este equipo distinto del par de HA). Los dos convierten un accidente silencioso en una decisión explícita.


:::info
**En pocas palabras:** el `commit` común rechaza un cambio que mueve suscriptores y muestra cuántos. Si es eso lo que quiere, escriba `commit remap`. En un equipo con `vrrp`, el `commit` también rechaza quedar distinto del par; si es una etapa de su cambio, escriba `commit diverge`.

:::

# `commit remap`: el bloqueo contra el desastre silencioso

Un `commit` común **rechaza** cambios que alteren el mapeo de suscriptores existentes (la dirección pública y el bloque de puertos de cada uno). Hay que pedirlos por su nombre, con `commit remap`.

El motivo: es el peor tipo de falla posible en este equipo. Agregar un prefijo público tumba **toda** la base de suscriptores al mismo tiempo, y la máquina no reporta nada anormal, porque, desde su punto de vista, no pasó nada anormal.

## Ejemplo: el rechazo y los números

El dataplane tiene las dos definiciones y corre la misma aritmética que correría después. La cuenta es exacta, no una estimación, y viene con dos suscriptores de ejemplo, de dónde a dónde:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Anote ese primer número en el ticket de cambio: es cuántos clientes van a llamar.

Qué campos del pool remapean está en [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).

# `commit diverge`: cuando el equipo forma par con otro

En un equipo que **sostiene una dirección de servicio con un par** —es decir, que tiene `vrrp` en una interfaz—, el `commit` compara la candidata con la configuración del par, la que usted copió a `/etc/prisma-routing/peer.conf`. **Rechaza** un cambio que haría que los dos mapearan suscriptores de formas distintas:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Por qué es rechazo y no aviso.** En modo determinístico el mapeo es función de la configuración. Dos equipos con el mismo pool coinciden sin intercambiar un byte. Dos equipos con pools distintos **fallan en silencio**: el failover pasa a mapear suscriptores a bloques que el otro equipo nunca usó, y los dos registran un día perfectamente normal. No hay ningún síntoma que notar después.

**Por qué existe la palabra que pasa por encima.** Dos equipos no hacen commit en el mismo instante. Toda ampliación de capacidad correcta hace divergir al par entre el primer commit y el segundo. Un rechazo sin salida saltaría en todo procedimiento correcto, y la salida terminaría siendo "dejar de copiar la configuración del par", que quita la verificación en lugar de la divergencia. `commit diverge` es usted diciendo que lo sabe, y el commit sigue.

**En un equipo que no forma par, nada de esto ocurre.** Sin `vrrp` en ninguna interfaz, un `peer.conf` ahí es material de comparación y nada más: el equipo **advierte** sobre la diferencia y aplica, como siempre hizo. Ningún archivo en `/etc` crea una relación que la configuración no declara.

# Próximo paso

* [commit cutoff: el prefijo que lleva su sesión](/s/wiki-es/doc/commit-cutoff-el-prefijo-que-lleva-su-sesion-p5i8Yr4PEp)
