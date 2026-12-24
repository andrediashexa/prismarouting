# Monitoreo y SNMP

Qué ve su NMS de este CGNAT, y qué hay que hacer para que aparezca la mitad más útil. Para quienes se encargan de Zabbix, LibreNMS o equivalentes.

Todo proveedor ya tiene una NMS, y es donde alguien realmente mira. Un CGNAT cuya única observabilidad es alguien conectado al propio equipo es un CGNAT que nadie supervisa hasta que el cliente llama.

# Cómo habilitar el agente

```
configure
 snmp enabled yes
 snmp listen-address 10.0.0.1
 snmp port 161
 snmp enterprise-number 65535
 snmp community <comunidad-de-solo-lectura>
 snmp-user nms
  auth sha <passphrase>
  priv aes <passphrase>
  exit
 commit
 exit
save
```

| Línea | Qué hace por usted | Si se omite |
|-------|--------------------|-------------|
| `snmp enabled yes` | activa el agente   | el agente queda desactivado, que es el valor predeterminado |
| `snmp listen-address` | las direcciones en las que atiende el agente, una o más, IPv4 e IPv6, separadas por espacio | el agente escucha solo en `127.0.0.1`, y ninguna NMS externa lo alcanza |
| `snmp port` | el puerto UDP      | `161`       |
| `snmp enterprise-number` | el número bajo el cual se sirve la MIB de Prisma (vea más abajo) | vale el número del producto |
| `snmp community` | una comunidad SNMPv2c, de solo lectura | solo consulta el v3 |
| `snmp-user` | un usuario SNMPv3, con `auth <sha\|md5>` y `priv <aes\|des>` | solo consulta el v2c |

Cualquiera de estas líneas vuelve al valor predeterminado con `no` delante: `no snmp enterprise-number` vuelve al número del producto, `no snmp listen-address` vuelve a `127.0.0.1` (a partir de la versión 0.143.2).

El `commit` rechaza un agente activado sin ninguna comunidad y sin ningún usuario v3: sería un agente que nadie puede consultar. Y el agente se verifica por su **efecto**: se escribe el archivo, el servicio se reinicia, y si no levanta con la configuración nueva, el equipo restaura la anterior y lo dice en el `commit`. En el arranque es distinto: un agente que no levanta (un `listen-address` que solo existe después de que suben las interfaces, por ejemplo) se vuelve una advertencia, el resto de la configuración se aplica y el SNMP se intenta de nuevo con las interfaces arriba — un equipo no deja de arrancar por culpa del SNMP.

A partir de la versión 0.144.1 el equipo responde **solo en SNMPv2c y SNMPv3**: una consulta en SNMPv1, incluso con la comunidad correcta, queda sin respuesta. El v1 no transporta contadores de 64 bits, así que los puertos del dataplane y los contadores de la MIB de Prisma ni siquiera aparecerían para él.

La configuración de SNMP contiene las comunidades, por eso solo **root** la lee. A partir de la versión 0.147.4, una sesión que no puede leerla (un administrador que no es root, por ejemplo) advierte debajo del `show running-config` que las líneas `snmp` son las de la última configuración guardada, y no las del equipo. Esa sesión no modifica el SNMP y solo graba un `save` con el SNMP de la configuración guardada, nunca desactivado. Antes de eso, un `save` hecho en la VTY desactivaba el SNMP en el siguiente arranque y borraba la comunidad.

El usuario v3 se crea con acceso de solo lectura y exige autenticación **y** privacidad: configure las dos líneas, `auth` y `priv`. El `commit` también funciona dentro del bloque `snmp-user`, sin necesidad de salir de él.

La comunidad y las frases secretas del v3 son contraseñas que viajan por la red, y se tratan como tales: `show running-config` muestra `<set, not shown>` en su lugar.

# Solo lectura, dos veces

El archivo de configuración del agente que genera el equipo contiene solo `rocommunity` y `rouser`, y **nunca** `rwcommunity`. Además, el propio agente responde a todo SET con `not-writable`.

La configuración pertenece a la VTY, donde se valida, se confirma con commit y es reversible. Un SET SNMP que reconfigura un CGNAT es una caída a un error de tipeo de distancia.

# Sin números viejos

Si el dataplane no está respondiendo, el agente sirve **nada** en lugar de los últimos valores que vio.


:::info
Un sistema de monitoreo que sigue reportando los números de ayer durante una falla **oculta** la falla; uno que reporta un hueco la muestra. Por eso la verificación de vida se ejecuta en **cada** consulta, antes de consultar la caché. Los números en sí quedan en caché durante diez segundos: consultar más rápido que eso devuelve el mismo valor.

:::

# Lo que se sirve

Lo que sirve el agente está dividido en tres páginas:

| Página | Qué trae |
|--------|----------|
| [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB) | los objetos del CGNAT, de los registros de conexión y del equipo |
| [Las MIB estándar que sirve el equipo](/s/wiki/doc/las-mib-estandar-que-sirve-el-equipo-pZQcWemY1f) | el equipo, los puertos, BGP, OSPF e IS-IS, NAT, VRRP, LACP, IP-MIB y sensores |
| [Zabbix y lo que el agente no sirve](/s/wiki/doc/zabbix-y-lo-que-el-agente-no-sirve-081gUFoyGJ) | la plantilla de Zabbix y la lista de lo que no se sirve |

# Avisos: el equipo informa cuando algo cambia

A partir de la versión 0.143.3, el equipo no espera a la siguiente consulta: **avisa** a la NMS cuando algo cambia, a cada destino configurado:

```
configure
 snmp trap-host 10.0.0.9 community <comunidad>
 snmp trap-host 10.0.0.10 community <comunidad> inform
 commit
 exit
```

Cada destino recibe **trap**, a menos que indique `inform`: el inform lo confirma el receptor y se reenvía hasta que lo haga. La comunidad del destino se trata como contraseña: `show running-config` muestra `<set, not shown>`. `no snmp trap-host <dirección>` deja de enviarle avisos.

| Cuándo | Aviso |
|--------|-------|
| un puerto del dataplane cae o vuelve | `linkDown`, `linkUp` |
| una sesión BGP cae o se establece | `bgpBackwardTransition`, `bgpEstablished` |
| un vecino OSPF cambia de estado | `ospfNbrStateChange` |
| un router VRRP cambia de estado | `vrrpStateChange`, con la interfaz, el VR ID y el estado |
| un pool llega al 90% de los bloques | `poolNearlyFull`, con el nombre del pool |
| se rechazan puertos | `portsRefused` |
| un transporte de registros se conecta o se cae | `recordsTransportChange` |
| se pierden registros de conexión | `recordsLost` |
| cambian los miembros activos de un bundle | `bundleMembersChange` |
| una actualización dejó el dataplane antiguo en ejecución | `dataplaneNotCurrent` |
| el self-test de arranque falló | `selfTestFailed` |
| se revirtió un `commit confirmed` que nadie confirmó | `configReverted` |
| el tuning espera un reinicio | `tuningBetweenPlans` |
| el trail de configuración dejó de verificar | `auditTrailDamaged` |
| un pool se queda sin ningún bloque libre | `poolExhausted`, con el nombre del pool (desde la 0.152.2) |
| el RX, la temperatura, la tensión, el bias o el TX de un módulo supera un umbral, o vuelve | `transceiverStateChange`, con el puerto y el nivel (desde la 0.152.2) |
| un módulo entra, sale o se reemplaza en una caja | `entConfigChange`, el aviso de la propia ENTITY-MIB |
| una sesión BFD cae o vuelve | `bfdSessDown`, `bfdSessUp` de la BFD-STD-MIB, con el índice de la sesión y el diagnóstico (desde la 0.152.3) |
| disco, memoria o carga superan el límite | los avisos estándar de net-snmp |

Puerto caído y sesión BGP caída ya eran avisos estándar (`linkDown`/`linkUp` de la IF-MIB y `bgpBackwardTransition` de bgpd), y por eso no recibieron un aviso propio del producto: no llegan dos veces. Login, commit y reinicio **no** tienen aviso: esos están en `show log`, que [va a un syslog](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) con `system` > `logging` y se sigue en vivo con `monitor log`.

**Sesión BFD.** Los avisos son los de la propia BFD-STD-MIB (RFC 7331): `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) cuando la sesión cae y `bfdSessUp` (`.0.1`) cuando vuelve. Cada uno trae `bfdSessDiag` con el índice de la sesión —el mismo de la tabla `bfdSessTable` que sirve el equipo, así que la NMS sabe qué fila consultar— y el diagnóstico: `1` es el tiempo de detección que expiró (el vecino dejó de responder), `3` es el vecino avisando que tiró la sesión. El BFD sigue detectando la caída en milisegundos y retirando las rutas en el acto; el aviso es lo que llega hasta 10 segundos después, porque sale del mismo vigilante que registra la caída en `show log` y que lee bfdd cada 10 segundos. Una sesión que cayó y volvió entre dos lecturas no se pierde: llegan los dos avisos. Cada sesión envía como máximo cuatro avisos en cinco minutos; si queda oscilando, la NMS recibe el estado final en cuanto la ventana lo permite. `bfdNotificationsEnable` responde `true(1)` solo mientras los avisos se están enviando de hecho —con al menos un `snmp trap-host` configurado— y `false(2)` sin destino.

Los avisos con nombre (`vrrpStateChange` y los demás) llegan como `mteTriggerFired` de la DISMAN-EVENT-MIB, con el nombre en el campo `mteHotTrigger`, y quedan bajo el mismo número de la MIB. El equipo verifica cada condición cada 30 o 60 segundos, así que el aviso llega hasta un minuto después del evento; el tuning y el trail, cada cinco minutos.

# Lo que conviene graficar

| Métrica | Por qué |
|---------|---------|
| suscriptores al 90% del bloque (`prSubscribersNearFull`) | es la alarma anticipada; cuando llega al 100% el cliente ya llamó |
| puerto rechazado (`prPortRefusals`) | cualquier subida es un suscriptor que no logra abrir conexiones |
| ocupación del pool (`prPoolUtilisation`) por encima del 80% | el pool se está quedando sin bloques para entregar |
| suscriptores del pool (`prPoolSubscribers`) cerca de `prPoolGuaranteed` | el pool está cerca de lo que puede garantizar |
| transporte activado y **no conectado** (`prLogTransportConnected`) | los registros de conexión están yendo al archivo de spill |
| registros perdidos (`prLogTransportDropped`, `prLogIpfixDropped`) subiendo | es un hueco en el log de retención |
| `prSystemDataplaneCurrent` falso | una actualización esperando un reinicio |
| `prSessionsFit` cerca de cero | las sesiones nuevas van a rechazarse por falta de memoria |
| el menor `prWorkerBlocksFree` cerca de cero | la porción de un worker va a empezar a rechazar suscriptores, con bloques libres en los otros |
| `prVrrpState` cambiando | hubo un cambio de rol en el HA |
| `prBundleActiveMembers` menor que `prBundleMembers` | el bundle está funcionando con menos patas de las que tiene |
| `prRadiusRefused` subiendo | el BNG está enviando accounting que el equipo no acepta |
| paquetes no pasados (`prPacketsDropped`) | una subida súbita suele ser un cambio de configuración o de ruta; `prDropTable` dice el motivo |
| sesiones PPPoE activas (`prBngSessionsActive`) cayendo de golpe | un enlace de acceso, el plano de control, o el RADIUS rechazando a los suscriptores que vuelven |
| Access-Request sin respuesta (`prBngRadiusAuthTimeouts`) subiendo | el servidor RADIUS, el camino hasta él, o un secreto distinto |
| `prBngRadiusState` en `failed` | el servidor se está omitiendo; sin ningún servidor vivo, nadie entra |
| `prBngShaperDroppedBoxBuffers` subiendo | suscriptores perdiendo paquetes que cabían en el plan: las colas ocupan todos los buffers que el equipo reserva para ellas |

Lo mismo se ve por la VTY, sin NMS:

```
show cgnat top                              quién está más cerca de llenar el bloque
show cgnat pool                             cuántos están cerca del límite, por franja de uso
show cgnat drops                            lo que no pasó, y por qué
show cgnat memory                           cuántas sesiones caben todavía en la memoria del CGNAT
show interface utilization <nombre>         cuánto está pasando por el puerto, ahora
```

`show interface utilization` muestrea los contadores del dataplane varias veces y muestra la tasa en bit/s de cada puerto, recibiendo y transmitiendo, con un pequeño gráfico de barras de las muestras de esa ejecución. Por defecto son 5 muestras cada 2 segundos; `interval <segundos>` (0,1 a 60) y `count <n>` (1 a 120) lo cambian, y el nombre del puerto al final limita a uno solo:

```
show interface utilization interval 1 count 30 enp2s0
```

Donde el dataplane informa la velocidad del enlace, las barras y el porcentaje son de la tasa de línea de ese puerto. Donde no la informa —toda interfaz virtual—, las barras se escalan por la muestra más alta de la ejecución, y el pie lo indica en lugar de inventar un porcentaje. Ctrl-C termina el muestreo antes del final y muestra lo que ya se midió. Es la respuesta a *"¿el enlace está lleno?"* sin esperar a que el gráfico de la NMS cierre el intervalo, pero no guarda historial entre una ejecución y otra: el historial es trabajo de la NMS.

# Cómo verificarlo

Desde la propia NMS, o desde cualquier máquina que alcance el `listen-address`:

```sh
snmpget -v2c -c <comunidad> <dirección> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <dirección> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
Que el agente responda los timeouts de la RFC 4008 confirma que está funcionando; los contadores de la MIB de Prisma, bajo `.1.3.6.1.4.1.67033.1`, muestran el CGNAT desde donde alguien mira.

:::

Si el agente no responde nada, verifique primero si el `listen-address` es una dirección que la NMS alcanza, y después si el dataplane está vivo (`show version`): con el dataplane detenido, el silencio es una respuesta intencional, no una falla del SNMP.

# Vea también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — los mismos números por la VTY
* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — qué hacer cuando `.4.0` y `.5.0` suben
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la referencia de los comandos `snmp`
* [Timeouts y los pisos de las RFC](/s/wiki-es/doc/timeouts-y-los-pisos-de-las-rfc-IgDiScQthb) — los valores que expone la RFC 4008
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — lecturas tipadas, telemetría y health check para un NMS
