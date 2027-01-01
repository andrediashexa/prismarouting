# Log de eventos: qué entra en el registro

Esta página explica qué guarda el registro de eventos del equipo, cuánto cabe en él y cómo leer cada línea.

# Quién escribe y cuánto cabe

El registro lo escribe quien actúa (la VTY, la API, los scripts del host) y un **vigilante** en el host. El vigilante lee el estado del equipo cada pocos segundos y registra lo que cambió desde la lectura anterior.

* No se copia nada del journal ni de los logs del FRR. La rutina que llena el journal no aparece aquí.
* El registro está en el volumen de registros del equipo y sobrevive a reinicios y actualizaciones.
* El tamaño es limitado: dos archivos de 256 KiB, unos 3000 eventos. Cuando se llena, sale el más antiguo.

Cada evento tiene la hora, un **nivel**, un **origen**, un **tipo** y una frase. Cuando se sabe, dice también quién lo hizo y desde dónde.

# Nivel: qué tan grave es

| Nivel | Cuándo |
|-------|--------|
| `error` | una alarma de módulo, el equipo desistiendo del dataplane |
| `warning` | algo que pide atención: enlace caído, sesión BGP saliendo de Established, un arranque que nadie pidió, login con contraseña incorrecta |
| `notice` | un cambio normal: commit, enlace de vuelta, sesión activa, login |
| `info` | rutina: logout, la cabeza del registro de sesiones PPPoE |

# Origen: quién lo vio

| Origen (`source`) | Quién lo vio |
|-----------------|--------------|
| `vty`           | una sesión de la VTY |
| `api`           | la API de gestión |
| `host`          | el host: el arranque, los logins, las placas que tiene Linux, el equipo desistiendo del dataplane, el plano de control PPPoE |
| `dataplane`     | los puertos del dataplane, sus módulos, los pools, la exportación de log del CGNAT |
| `routing`       | el FRR: sesiones BGP y BFD |

El **dataplane** es la parte del equipo que reenvía los paquetes. El **FRR** es el software de enrutamiento (BGP, OSPF, BFD).

# Tipo: qué pasó

| Tipo (`kind`) | Qué es |
|-------------|--------|
| `commit`, `rollback`, `confirm`, `confirm-expired` | la configuración cambió, volvió atrás, se confirmó, o un `commit confirmed` venció y se deshizo |
| `asked`     | un reinicio, actualización, reboot o apagado pedido, y por quién |
| `start`, `boot`, `upgraded` | el dataplane, el enrutamiento o el plano de control PPPoE arrancó, **con la causa**; el equipo arrancó; una actualización terminó |
| `settings`  | la configuración de SNMP, de la API o de `system` > `logging` aplicada o rechazada por un commit |
| `link`      | el enlace de un puerto cayó o volvió, de forma administrativa o no; o cayó y volvió entre dos lecturas, con cuántas veces |
| `transceiver` | módulo insertado, retirado, cambiado; RX o temperatura más allá de un aviso o una alarma, y de vuelta |
| `bgp`, `bfd` | sesión activa, o caída con el motivo del FRR o el diagnóstico del bfdd |
| `pool`      | pool CGNAT sin bloque libre, y con bloque libre de nuevo |
| `collector` | la exportación de los registros del CGNAT perdió o alcanzó su colector |
| `login`     | login, logout, login con contraseña incorrecta |
| `gave-up`   | el equipo desistió del dataplane, o un `system dataplane restart` no terminó |
| `exit`, `radius`, `trail` | con PPPoE: el plano de control se detuvo, un servidor RADIUS cayó o volvió, la cabeza del registro de sesiones |

# Dos reglas contra el ruido


1. **Algo que cae y vuelve sin parar** sale cuatro veces en 5 minutos. A partir de ahí, sale una línea por ventana de 5 minutos, con la cuenta.
2. **Lo que ya estaba mal cuando el vigilante arrancó** (un puerto habilitado sin enlace, un módulo más allá del aviso, una sesión configurada que no subió) se dice una vez por arranque, en presente, empezando por `standing at start:`.

# Próximo paso

[Log de eventos: leerlo en el propio equipo](/s/wiki-es/doc/log-de-eventos-leerlo-en-el-propio-equipo-9PD0bEck67)
