# Diagnóstico: síntomas conocidos

Esta página lista síntomas que ya aparecieron en producción, con la causa probable y qué hacer. Busque su síntoma en el grupo correcto.

# Enlace y capa física

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| un lado reclama una caída y la configuración está en pie | cable, transceiver o el otro lado | `show interface terse`: `Admin up` con `Link down` lo confirma |
| `show interface` anota errores de CRC en un puerto | fibra sucia o dañada, conector, o uno de los módulos | compare la potencia de RX de `show interface <nome> transceiver` con la de TX del otro lado; vea [errores de CRC](/s/wiki-es/doc/diagnostico-errores-de-crc-en-un-puerto-optico-EU4saQht7P) |
| `show interface` anota `rx power ... below its low warning` | llega poca luz: fibra, conector, un tramo demasiado largo, o el láser del otro lado | vea [errores de CRC](/s/wiki-es/doc/diagnostico-errores-de-crc-en-un-puerto-optico-EU4saQht7P) |
| puerto que se cayó y volvió demasiado rápido para que alguien lo viera | —              | `show log kind link`: `went down and came back between two readings (N time(s))`. El dataplane cuenta cada caída de enlace del puerto, y Linux, las de las placas que quedaron con él; la caída se registra aunque las dos lecturas hayan visto el enlace en pie |
| el módulo de la placa de gestión (la que quedó con Linux) | —              | `show log kind transceiver`: módulo insertado, retirado, luz por debajo del aviso, con la placa nombrada `(held by Linux)` y origen `host`. Una placa virtio, que no tiene módulo, no genera ningún evento |

# CGNAT y suscriptores

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| FTP/RTSP/PPTP conectan, pero la transferencia no empieza | el ALG correspondiente está apagado en el pool | vuelva a encender el ALG en el pool |
| las conexiones se traban sin error, en ciertos caminos | el MSS no se reduce | configure `tcp-mss auto` |
| suscriptor sin traducción, y el pool no se llena | su prefijo está cubierto por un `bypass source` | revise las listas de bypass |
| todo se cayó al mismo tiempo, sin alarma | un cambio de mapeo aplicado con `commit remap` | revise `show cgnat history` |
| sesiones nuevas rechazadas con el equipo en pie | la memoria del CGNAT se llenó, y el equipo rechaza en lugar de caerse | `show cgnat memory`. `memory` en `nat` > `cgnat` da más, a partir del próximo arranque |
| el suscriptor no alcanza el propio equipo (gateway, DNS, SSH) | las versiones anteriores a la 0.136.1 traducían el tráfico hacia las direcciones del equipo | actualice |
| todos los suscriptores PPPoE se cayeron juntos | el plano de control PPPoE se detuvo | `show log kind exit` dice por qué (el código, la señal, un commit); `show log kind start` dice quién lo volvió a poner en marcha |

# Enrutamiento

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| adyacencia OSPF trabada en Exchange | MTU heredada del TAP (el valor por defecto del equipo, 1500; 9000 en un equipo instalado antes de la 0.152.1) | ajústela con `mtu` dentro de `interface` |
| `show bgp` (o `ospf`, o `isis`) no responde | un daemon detenido recibe configuración y no llega a ninguna parte | `show version` nombra los daemons detenidos |
| la sesión BGP se cayó y volvió sin que nadie lo viera | —              | `show log kind bgp`: cada caída con el motivo del FRR, y `went down and came back between two readings` cuando se cayó y volvió entre dos lecturas |

# Arranque y dataplane

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| un servicio no arranca en el primer arranque | falla en `prisma-routing.service` | revise `prisma-routing.service`; el autotest imprime su último mensaje |
| el autotest dice `the records mirror is DEGRADED` | uno de los dos discos de registros murió | el equipo funciona, pero la retención pende de un hilo |
| el equipo arrancó, enruta y no reenvía; `show interface` sin las placas | el dataplane se rindió al intentar arrancar | lea `/var/log/prisma-routing/why-the-dataplane-stopped`; vea [El equipo arrancó y no reenvía](/s/wiki-es/doc/el-equipo-arranco-y-no-reenvia-DtycFpWiAw) |
| el equipo arrancó y parte de la configuración no se aplicó | una placa que la configuración guardada nombra no estaba presente en el arranque; el resto se aplicó | `show configuration pending` dice qué espera por ella. `save` se rechaza mientras haya algo pendiente; cuando la placa aparece, el equipo aplica lo que faltaba, y `clear configuration pending` renuncia a ella |
| el equipo quedó sin placas después de un reinicio | el dataplane abandonado, o el `system dataplane restart` que no terminó | `show log kind gave-up` dice cuál y por qué |
| `show system uptime` dice `restarted after the boot` | un `system dataplane restart` (de quién), una actualización, o `unexpected` (nadie lo pidió) | `show log source dataplane` dice la causa; en el caso `unexpected`, `why-the-dataplane-stopped` suele tener el motivo |

# Dos trampas de diagnóstico

* **La CLI de texto del dataplane sale con código 0 aunque falle.** Por eso la VTY no habla con el dataplane por texto: usa la API binaria, que responde si salió bien. Nada en esta wiki le pide bajar hasta ahí, y el código de retorno que vería allí no prueba nada.
* **Un contador no es evidencia.** Un ALG incrementa su contador tanto si la reescritura salió bien como si no. Revise el paquete, no el contador.

# Ver también

* [Diagnóstico: qué comando responde cada pregunta](/s/wiki-es/doc/diagnostico-que-comando-responde-cada-pregunta-0XSrVF9iD6)
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I)
