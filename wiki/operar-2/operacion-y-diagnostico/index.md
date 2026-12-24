# Operación y diagnóstico

Las reglas que evitan incidentes, el orden en que la máquina arranca, y por dónde empezar cuando alguien reclama. Para quien tiene el equipo en producción.

Lo que reunía esta página está ahora en tres:

| Página | Qué trae |
|--------|----------|
| [Reglas que evitan incidentes](/s/wiki/doc/reglas-que-evitan-incidentes-JvnIAEVaXt) | las reglas que evitan incidentes |
| [Servicios y orden de arranque](/s/wiki/doc/servicios-y-orden-de-arranque-xVP9rtwDSR) | los servicios, el orden de arranque y qué hace cada uno |

# Diagnóstico

```mermaid
flowchart TD
    P["Alguien reclamó"] --> Q{"¿Cuántos afectados?"}
    Q -->|"un suscriptor"| S["show cgnat subscriber &lt;ip&gt;"]
    Q -->|"todos, de una vez"| T["¿Cambio de mapeo?<br/>show cgnat history"]
    Q -->|"un servicio específico"| A["FTP/RTSP/PPTP → ALG<br/>se traba a la mitad → tcp-mss"]
    S --> S1{"respuesta"}
    S1 -->|"not inside any configured pool"| E1["el prefijo inside no cubre la IP"]
    S1 -->|"bloque lleno"| E2["max-blocks / block-size"]
    S1 -->|"normal"| E3["show cgnat drops"]
    E3 --> E4["'no pool for source address'<br/>o uRPF bloqueando"]
```

## Por dónde empezar

| Pregunta | Comando |
|----------|---------|
| "este suscriptor no navega" | `show cgnat subscriber <ip-interna>` |
| "se están perdiendo paquetes" | `show cgnat drops` |
| "¿de quién era esta IP:puerto?" | `show cgnat translation <ip> <puerto>` |
| "¿se va a llenar el pool?" | `show cgnat top` |
| "¿cuántas sesiones, por hilo?" | `show cgnat session` |
| "¿el colector está recibiendo?" | `show cgnat logging`, y `show log kind collector` para cuándo desapareció y volvió |
| "¿qué pasó en el equipo?" | `show log` |
| "¿quién hizo commit, y desde dónde?" | `show log source vty` (o `source api`) |
| "¿por qué se reinició el dataplane?" | `show log source dataplane`, y la línea `started by:` de `show system uptime` |
| "¿se cayó este puerto? ¿cuándo, y cuántas veces?" | `show log kind link` |
| "¿por qué se cayó la sesión BGP?" | `show log kind bgp` (el motivo de FRR) y `show log kind bfd` |
| "¿quién entró al equipo, y quién se equivocó de contraseña?" | `show log kind login` |
| "¿se agotó el pool?" | `show log kind pool` |
| "¿qué ya estaba mal cuando arrancó el equipo?" | `show log` — las líneas `standing at start:` de la primera lectura del arranque |
| "quiero ver los eventos llegando" | `monitor log` (los mismos filtros; Ctrl-C para detener) |
| "¿los eventos están llegando a mi syslog?" | `show system logging` — vea [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) |
| "¿quién cambió el pool, y cuándo?" | `show cgnat history` |
| "¿qué estoy a punto de aplicar?" | `show configuration compare` |
| "¿qué versión es esta máquina?" | `show version` |
| "¿qué daemons de enrutamiento están en pie?" | `show version` |
| "¿se cayó el puerto o alguien hizo shutdown?" | `show interface terse` |
| "¿para qué sirve este puerto?" | `show interface description` |
| "¿el enlace está lleno?" | `show interface utilization <nombre>` |
| "¿cuánta luz llega a este puerto? ¿el módulo está bien?" | `show interface <nombre> transceiver` |
| "¿caben más sesiones en la memoria del CGNAT?" | `show cgnat memory` |
| "¿qué ALGs están vigentes?" | `show cgnat alg` |
| "¿el trail de configuración fue adulterado?" | `show cgnat history verify` |
| "¿qué placas tiene el equipo, y cuál tomó?" | `show hardware` |
| "¿qué núcleos hacen qué?" | `show system cpu` |
| "¿el ajuste del equipo está bien? ¿qué cambiar?" | `show system tuning` y `show system tuning advice` |
| "¿qué de la configuración guardada quedó esperando una placa?" | `show configuration pending` |
| "¿qué tan ocupado está cada núcleo? ¿hay steal?" | `show system cpu cores` |
| "¿cómo está dividida la memoria?" | `show system memory` |
| "¿el agregado LACP está completo?" | `show lacp` |
| "¿el equipo alcanza este destino?" | `ping`, `traceroute` o `mtr` |

## Síntomas conocidos

| Síntoma | Causa probable |
|---------|----------------|
| Adyacencia OSPF trabada en Exchange | MTU heredada del TAP (el valor por defecto del equipo, 1500; 9000 en un equipo instalado antes de la 0.152.1). Ajuste con `mtu` dentro de `interface` |
| Un lado se queja de caída y la configuración está en pie | `show interface terse`: `Admin up` con `Link down` es cable, transceiver o el otro lado |
| `show interface` anota errores de CRC en un puerto | fibra sucia o dañada, conector, o uno de los módulos: compare la potencia de RX de `show interface <nombre> transceiver` con la de TX del otro lado (abajo) |
| `show interface` anota `rx power ... below its low warning` | llega poca luz: fibra, conector, un tramo demasiado largo, o el láser del otro lado |
| FTP/RTSP/PPTP conectan pero la transferencia no empieza | ALG correspondiente desactivado en el pool |
| Las conexiones se traban sin error, en ciertos caminos | MSS no reducido — configure `tcp-mss auto` |
| Suscriptor sin traducción y el pool no se llena | su prefijo está cubierto por un `bypass source` |
| El servicio no arranca en el primer arranque | ver `prisma-routing.service`; el self-test imprime su último mensaje |
| El autotest de arranque dice `the records mirror is DEGRADED` | murió uno de los dos discos de registros; el equipo funciona, la retención está pendiendo de un hilo |
| Todo se cayó al mismo tiempo, sin alarma | cambio de mapeo aplicado con `commit remap` |
| `show bgp` (u `ospf`, o `isis`) no responde | `show version` nombra los daemons detenidos; uno detenido recibe configuración y no llega a ningún lado |
| El equipo arrancó, enruta y no reenvía; `show interface` sin las placas | el dataplane se rindió al intentar arrancar: lea `/var/log/prisma-routing/why-the-dataplane-stopped` |
| La sesión BGP se cayó y volvió sin que nadie lo viera | `show log kind bgp`: cada caída con el motivo de FRR, y `went down and came back between two readings` cuando cayó y volvió entre dos lecturas |
| Puerto que se cayó y volvió demasiado rápido para que alguien lo viera | `show log kind link`: `went down and came back between two readings (N time(s))` — el dataplane cuenta cada caída de link del puerto, y Linux, las de las placas que quedaron con él; la caída se registra aunque las dos lecturas hayan visto el link en pie |
| El módulo de la placa de gestión (la que quedó con Linux) | `show log kind transceiver`: módulo insertado, retirado, luz por debajo de la advertencia, con la placa nombrada `(held by Linux)` y origen `host`; una placa virtio, que no tiene módulo, no genera ningún evento |
| El equipo arrancó y parte de la configuración no se aplicó | una placa que la configuración guardada nombra no estaba en el arranque: el resto se aplicó, y `show configuration pending` dice qué espera por ella. `save` se rechaza mientras haya algo pendiente; cuando la placa aparece, el equipo aplica lo que faltaba, y `clear configuration pending` renuncia a ella |
| El equipo quedó sin placas después de un reinicio | `show log kind gave-up`: el dataplane abandonado, o el `system dataplane restart` que no terminó, y por qué |
| Todos los suscriptores PPPoE se cayeron juntos | `show log kind exit`: el plano de control PPPoE se detuvo, y por qué (el código, la señal, un commit); `show log kind start` dice quién lo volvió a levantar |
| `show system uptime` dice `restarted after the boot` | `show log source dataplane` dice la causa: un `system dataplane restart` (de quién), una actualización, o `unexpected` — nadie lo pidió, y `why-the-dataplane-stopped` suele tener el motivo |
| Sesiones nuevas rechazadas con el equipo en pie | `show cgnat memory`: la memoria del CGNAT se llenó, y el equipo rechaza en lugar de caerse. `memory` en `nat` > `cgnat` da más, a partir del próximo arranque |
| El suscriptor no alcanza el propio equipo (gateway, DNS, SSH) | las versiones anteriores a la 0.136.1 traducían el tráfico hacia las direcciones del equipo; actualice |

## Errores de CRC en un puerto óptico

Un error de CRC es una trama que llegó corrupta. En un puerto óptico, casi siempre es la capa física: fibra sucia, doblada o dañada, conector mal encajado, o un módulo al final de su vida útil — de este lado o del otro. Así nació este diagnóstico: un puerto del X520 contando el 0,58% de las tramas con error de CRC, y nadie podía leer la potencia óptica del lado del equipo para compararla con la del switch.


1. `show interface` muestra la nota cuando la tasa supera el 0,01% desde que empezaron los contadores.
2. `show interface <nombre> transceiver` da la potencia de RX de **este** lado, y la de TX. En el switch del otro lado, `display transceiver interface <puerto> verbose` (Huawei) o `show interfaces diagnostics optics <puerto>` (Junos) da las suyas.
3. Compare: la RX de un lado debe ser la TX del otro menos la pérdida del enlace (fibra y conectores, algunos dB en un enlace corto). Una RX muy por debajo de la TX del otro lado es pérdida en el camino — limpie y vuelva a encajar los conectores, cambie el patch cord. RX normal en ambos lados con CRC que continúa apunta a uno de los módulos.
4. El estado de cada línea dice si el propio módulo considera el valor fuera de rango: `low warn` antes de `low alarm`.

La lectura no detiene el reenvío: no hace falta devolver la placa a Linux para usar `ethtool -m`, que era el único camino antes de la 0.151.15 y tiraba el dataplane. El mismo valor va por SNMP (`prTransceiver`, con ítems y triggers en la plantilla de Zabbix) y por la API (`ListTransceivers`).

## Dos trampas de diagnóstico

**La CLI de texto del dataplane sale con código 0 incluso cuando falla.** Por eso la VTY no habla con el dataplane por texto: usa la API binaria, que responde si salió bien. Nada en esta wiki le pide que baje hasta allí, y el código de retorno que vería allí no prueba nada.

**Un contador no es evidencia.** Un ALG incrementa su contador haya salido bien la reescritura o no. Verifique el paquete, no el contador.

# Ausencias conocidas

No las reporte como falla — son decisiones registradas:

* **Sincronización de sesiones en el failover** — rechazada por costo. El par activo/standby existe y preserva la dirección pública y el bloque de puertos; las conexiones en curso se caen, como en cualquier NAT.
* **Cifras de throughput** — los bits por segundo no se midieron en una placa que DPDK controle de forma nativa. Lo que **sí** se midió es cuánto le cuesta un paquete a los nodos de traducción, en ciclos de CPU. Cualquier cifra en bit/s no está verificada.
* **Log por flujo** — rechazado por diseño.
* **Migración gradual de pool** — daría dos mapeos para un suscriptor, y la aritmética inversa no sabría distinguirlos, renunciando exactamente a la propiedad que el modo determinístico existe para proveer.

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la referencia de cada comando de diagnóstico
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — los mismos números en la NMS
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — la corrección, después del diagnóstico
