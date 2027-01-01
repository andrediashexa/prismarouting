# uRPF y orígenes falsificados

Esta página explica qué pasa cuando llega un paquete con una dirección de origen que el remitente no posee, por qué eso es un problema de **prueba** y no solo de seguridad, y qué resuelve el uRPF y qué no resuelve.


:::info
**En pocas palabras:** active `urpf strict` en la interfaz interna (la de `cgnat inside`). Descarta los paquetes cuyo origen no enruta de vuelta por la interfaz de llegada, antes de la traducción. Viene desactivado por defecto. **No** detecta a un suscriptor que falsifica la dirección del vecino.

:::

# Por qué esto importa más aquí que en un router común

Las demás propiedades de este equipo existen para que el log pueda **responder**. Esta existe para impedir que quede **equivocado** con toda confianza.

Un paquete que llega a una interfaz interna con origen falsificado se traduce como cualquier otro. Recibe un puerto del bloque de esa dirección y, en modo determinístico, se atribuye a ese suscriptor por aritmética, durante todo el tiempo que alguien quiera preguntar.


:::warning
El registro queda **indistinguible de uno verdadero**, porque nada en el sistema conoce la diferencia. Una orden judicial respondida con ese registro señala a un suscriptor que no hizo nada.

:::

# La defensa: uRPF

El **uRPF** (*unicast Reverse Path Forwarding*) verifica si la dirección de origen **enruta de vuelta por el camino por donde vino el paquete**. Es como verificar si el remitente de una carta vive de verdad en la calle de donde salió. Es una función del propio dataplane, se habilita por interfaz y viene **desactivada por defecto**.

## Activar


1. Actívelo en la interfaz **interna**, la que tiene `cgnat inside` en su bloque:

   ```
   configure
    interface enp2s0
     urpf strict
     exit
    commit
   ```
2. El cambio se aplica en el momento, sin tirar sesiones. Va al archivo con el próximo `save`.

Para desactivarlo, use `urpf off` o `no urpf`.

## Los modos

| Modo | Acepta | Dónde usarlo |
|------|--------|--------------|
| `strict` | la ruta del origen apunta a la interfaz por donde llegó el paquete | la interfaz interna de un CGNAT |
| `loose` | el origen tiene ruta en algún lugar | topologías asimétricas, donde `strict` tiraría tráfico correcto |
| `off`, o ausente (por defecto) | cualquier cosa | donde no se conoce el camino de retorno |


:::warning
**Desactivado por defecto a propósito.** Activar `strict` en una topología con caminos de retorno asimétricos tira tráfico que funcionaba un instante antes, y lo hace en silencio: no hay más síntoma que algunas cosas dejan de funcionar. Esa decisión le corresponde a quien conoce la topología.

:::

## Dónde aparece el descarte

La verificación se ejecuta **antes** de la traducción. Un paquete rechazado nunca llega al CGNAT: no se toma ningún puerto del bloque al que apuntaba, y no existe ninguna sesión para atribuir a nadie.

Por eso el descarte del uRPF **no aparece** en `show cgnat drops`. Esa pantalla cuenta solo lo que rechazó el propio CGNAT. Son cosas diferentes:

| Contador | Dónde verlo | Qué significa |
|----------|-------------|---------------|
| descarte del uRPF | contador de descartes de la interfaz, en `show interface <nombre>` | ataque o error de configuración |
| `no pool for source address` | `show cgnat drops` | una dirección que este equipo simplemente no traduce |

# Dónde se detiene la protección


:::warning
**Un suscriptor que falsifica la dirección del vecino no es detectado.** En la topología común, todo suscriptor de un pool es alcanzable por la misma interfaz interna. Así que la tabla de reenvío (FIB) responde "sí, por ahí" para la dirección de la víctima exactamente como responde para la del atacante. El `strict` lo deja pasar, y el mapeo se atribuye al vecino.

:::

Ese es el límite de lo que una verificación **de ruta** puede ver, y no es una brecha que un uRPF mejor pueda cerrar. Detectar eso exige:

* la dirección atada al suscriptor a quien se entregó (correlación con RADIUS o DHCP); o
* la red de acceso rechazando la falsificación antes de que el paquete llegue aquí, que es donde resulta más barato hacerlo.

Lo que el uRPF **detecta**: todo lo que viene de fuera del espacio de suscriptores inyectado en un enlace interno, y el tráfico de un enlace de acceso que reclama direcciones que pertenecen a otro. En un equipo con más de una interfaz interna, eso es la mayor parte.

Este límite está **verificado**, no solo descrito: la prueba envía la dirección de un vecino por la interfaz correcta y exige que se traduzca. Si alguien algún día afirmara lo contrario, la prueba fallaría.

# Cómo saber si salió bien


1. Vea la interfaz:

   ```
   show interface enp2s0
   ```

   La pantalla trae una línea `urpf` con el modo que el **dataplane** está aplicando (`strict`, `loose` u `off`), leído del equipo y no del archivo, y los contadores del puerto, donde entran los descartes.
2. El autotest de arranque verifica lo mismo en cada arranque. Cuando la configuración guardada activa el uRPF en alguna interfaz, dice si el dataplane realmente lo tiene activado. Con todo correcto, la línea es:

   ```
     [ ok ] uRPF is on in the dataplane, as the saved configuration asks
   ```

   Si la configuración lo pide y el dataplane no lo tiene, el autotest marca una falla: una protección que no está ahí no tiene ningún contador que la delate.


:::success
Con `urpf strict` en la interfaz interna, `show interface` confirmando el modo y el tráfico legítimo pasando con normalidad (`show cgnat top` con los suscriptores de siempre): usted cerró la puerta al origen falsificado que viene de fuera del espacio de suscriptores, sin tirar a quien estaba bien.

:::

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — el bloque `interface` donde se configura `urpf`
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — el registro que esto protege
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — por dónde empezar cuando un suscriptor desaparece
