# Diagnóstico: qué comando responde cada pregunta

Esta página pone la pregunta que llega en el ticket junto al comando que la responde. Las preguntas están agrupadas por tema.

# Suscriptores y CGNAT

| Pregunta | Comando |
|----------|---------|
| "este suscriptor no navega" | `show cgnat subscriber <ip-interno>` |
| "se están perdiendo paquetes" | `show cgnat drops` |
| "¿de quién era esta IP:puerto?" | `show cgnat translation <ip> <porta>` |
| "¿se va a llenar el pool?" | `show cgnat top` |
| "¿cuántas sesiones, por thread?" | `show cgnat session` |
| "¿caben más sesiones en la memoria del CGNAT?" | `show cgnat memory` |
| "¿qué ALGs están vigentes?" | `show cgnat alg` |
| "¿el colector está recibiendo?" | `show cgnat logging`, y `show log kind collector` para cuando desapareció y volvió |

# Configuración y auditoría

| Pregunta | Comando |
|----------|---------|
| "¿quién cambió el pool, y cuándo?" | `show cgnat history` |
| "¿el historial de configuración fue adulterado?" | `show cgnat history verify` |
| "¿qué estoy a punto de aplicar?" | `show configuration compare` |
| "¿qué parte de la configuración guardada quedó esperando una placa?" | `show configuration pending` |
| "¿quién hizo commit, y desde dónde?" | `show log source vty` (o `source api`) |

# El registro de eventos del equipo

| Pregunta | Comando |
|----------|---------|
| "¿qué pasó en el equipo?" | `show log` |
| "¿por qué se reinició el dataplane?" | `show log source dataplane`, y la línea `started by:` de `show system uptime` |
| "¿se cayó este puerto? ¿cuándo, y cuántas veces?" | `show log kind link` |
| "¿por qué se cayó la sesión BGP?" | `show log kind bgp` (el motivo del FRR) y `show log kind bfd` |
| "¿quién entró al equipo, y quién se equivocó de contraseña?" | `show log kind login` |
| "¿se agotó el pool?" | `show log kind pool` |
| "¿qué ya estaba mal cuando arrancó el equipo?" | `show log`: las líneas `standing at start:` de la primera lectura del arranque |
| "quiero ver los eventos a medida que llegan" | `monitor log` (los mismos filtros; Ctrl-C lo detiene) |
| "¿los eventos están llegando a mi syslog?" | `show system logging`; vea [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) |

# Interfaces y enlaces

| Pregunta | Comando |
|----------|---------|
| "¿el puerto se cayó o alguien hizo shutdown?" | `show interface terse` |
| "¿para qué sirve este puerto?" | `show interface description` |
| "¿el enlace está lleno?" | `show interface utilization <nome>` |
| "¿cuánta luz llega a este puerto? ¿el módulo está bien?" | `show interface <nome> transceiver` |
| "¿el agregado LACP está completo?" | `show lacp` |
| "¿el equipo alcanza este destino?" | `ping`, `traceroute` o `mtr` |

# Sistema y hardware

| Pregunta | Comando |
|----------|---------|
| "¿qué versión tiene esta máquina?" | `show version` |
| "¿qué daemons de enrutamiento están en marcha?" | `show version` |
| "¿qué placas tiene el equipo, y cuál tomó?" | `show hardware` |
| "¿qué núcleos hacen qué?" | `show system cpu` |
| "¿qué tan ocupado está cada núcleo? ¿hay steal?" | `show system cpu cores` |
| "¿cómo está dividida la memoria?" | `show system memory` |
| "¿el ajuste del equipo está bien? ¿qué cambiar?" | `show system tuning` y `show system tuning advice` |

# Ver también

* [Diagnóstico: síntomas conocidos](/s/wiki-es/doc/diagnostico-sintomas-conocidos-voJeTB8ZM6)
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX)
