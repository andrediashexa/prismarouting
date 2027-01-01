# Avisos: el equipo informa cuando algo cambia

Esta página muestra cómo hacer que el equipo avise a la NMS cuando algo cambia, sin esperar a la siguiente consulta, y lista los avisos que envía.


:::info
**En pocas palabras:** configure un `snmp trap-host` por destino. El equipo envía **traps** (sin confirmación) o **informs** (confirmados y reenviados). Los avisos con nombre llegan hasta un minuto después del evento; el login, el commit y el reinicio quedan en el log, no en avisos.

:::

# Configurar los destinos

A partir de la versión 0.143.3, el equipo **avisa** a la NMS cuando algo cambia, a cada destino configurado.


1. Agregue un destino por línea:

   ```
   configure
    snmp trap-host 10.0.0.9 community <comunidade>
    snmp trap-host 10.0.0.10 community <comunidade> inform
    commit
    exit
   ```
2. Elija el tipo. Cada destino recibe **trap**, a menos que diga `inform`. El receptor confirma el inform, y este se reenvía hasta que lo haga.

* La comunidad del destino se trata como contraseña: `show running-config` muestra `<set, not shown>`.
* `no snmp trap-host <dirección>` deja de enviarle avisos.

# Los avisos

| Cuándo | Aviso |
|--------|-------|
| un puerto del dataplane cae o vuelve | `linkDown`, `linkUp` |
| una sesión BGP cae o se establece | `bgpBackwardTransition`, `bgpEstablished` |
| un vecino OSPF cambia de estado | `ospfNbrStateChange` |
| un router VRRP cambia de estado | `vrrpStateChange`, con la interfaz, el VR ID y el estado |
| un pool llega al 90% de los bloques | `poolNearlyFull`, con el nombre del pool |
| se rechazan puertos | `portsRefused` |
| un transporte de registros se conecta o cae | `recordsTransportChange` |
| se pierden registros de conexión | `recordsLost` |
| cambian los miembros activos de un bundle | `bundleMembersChange` |
| una actualización dejó el dataplane antiguo en ejecución | `dataplaneNotCurrent` |
| el self-test del arranque falló | `selfTestFailed` |
| se revirtió un `commit confirmed` que nadie confirmó | `configReverted` |
| el tuning espera un reinicio | `tuningBetweenPlans` |
| el trail de configuración dejó de verificar | `auditTrailDamaged` |
| un pool se queda sin ningún bloque libre | `poolExhausted`, con el nombre del pool (desde la 0.152.2) |
| el RX, la temperatura, la tensión, el bias o el TX de un módulo pasa un umbral, o vuelve | `transceiverStateChange`, con el puerto y el nivel (desde la 0.152.2) |
| un módulo entra, sale o se cambia en una jaula | `entConfigChange`, el aviso de la propia ENTITY-MIB |
| una sesión BFD cae o vuelve | `bfdSessDown`, `bfdSessUp` de la BFD-STD-MIB, con el índice de la sesión y el diagnóstico (desde la 0.152.3) |
| el disco, la memoria o la carga pasan el límite | los avisos estándar de net-snmp |

## Lo que no tiene aviso propio

* **El puerto caído y la sesión BGP caída** ya eran avisos estándar (`linkDown`/`linkUp` de la IF-MIB y `bgpBackwardTransition` de bgpd). Por eso no recibieron un aviso propio del producto: no llegan dos veces.
* **El login, el commit y el reinicio** no tienen aviso. Están en `show log`, que [va a un syslog](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) con `system` > `logging` y se sigue en vivo con `monitor log`.

## Cuánto tarda el aviso

Los avisos con nombre (`vrrpStateChange` y los demás) llegan como `mteTriggerFired` de la DISMAN-EVENT-MIB, con el nombre en el campo `mteHotTrigger`, y quedan bajo el mismo número de la MIB. El equipo verifica cada condición cada 30 o 60 segundos, así que el aviso llega **hasta un minuto** después del evento. El tuning y el trail se verifican cada cinco minutos.

# Sesión BFD

El **BFD** es un protocolo que detecta en milisegundos si el vecino dejó de responder. Los avisos son los de la propia BFD-STD-MIB (RFC 7331):

* `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) cuando la sesión cae;
* `bfdSessUp` (`.0.1`) cuando vuelve.

Cada uno trae `bfdSessDiag` con el índice de la sesión (el mismo de la tabla `bfdSessTable` que sirve el equipo, así que la NMS sabe qué fila consultar) y el diagnóstico:

| Diagnóstico | Significa |
|-------------|-----------|
| `1`         | el tiempo de detección expiró: el vecino dejó de responder |
| `3`         | el vecino avisó que tiró la sesión |

Comportamiento que usted debe conocer:

* El BFD sigue detectando la caída en milisegundos y retirando las rutas en el acto. Es el **aviso** el que llega hasta 10 segundos después, porque sale del mismo vigilante que registra la caída en `show log` y que lee bfdd cada 10 segundos.
* Una sesión que cayó y volvió entre dos lecturas no se pierde: llegan los dos avisos.
* Cada sesión envía como máximo cuatro avisos en cinco minutos. Si queda oscilando, la NMS recibe el estado final en cuanto la ventana lo permite.
* `bfdNotificationsEnable` responde `true(1)` solo mientras los avisos se están enviando de hecho (con al menos un `snmp trap-host` configurado), y `false(2)` sin destino.

# Cómo saber si salió bien

Baje y vuelva a subir un puerto de prueba del dataplane: el receptor de traps de la NMS debe recibir `linkDown` y después `linkUp`.

# Próximo paso

[Lo que conviene graficar](/s/wiki-es/doc/lo-que-conviene-graficar-vqMk5DOktz)
