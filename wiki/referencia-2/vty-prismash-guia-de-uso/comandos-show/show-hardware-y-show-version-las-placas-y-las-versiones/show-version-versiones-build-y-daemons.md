# show version: versiones, build y daemons

Esta página muestra cómo leer `show version`: las versiones, qué build está usando ahora el dataplane y qué daemons de enrutamiento están levantados. El equipo lo envía aquí cuando un `show bgp`, un `show ospf` o un `show isis` no responde, y cuando un `commit` rechaza una instancia de enrutamiento.


:::info
**En pocas palabras:** la pantalla nombra los daemons que corren y los detenidos, uno por uno. Si `plugin:` es distinto de la primera línea, el equipo se actualizó y el dataplane todavía corre el build antiguo hasta un reboot o `system dataplane restart`.

:::

# Ejemplo

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

# Cómo leer cada línea

| Línea | Qué significa | Normal frente a problema |
|-------|---------------|--------------------------|
| `Prisma Routing` | La versión de lo que está instalado en disco | El sufijo entre paréntesis identifica el árbol del que salió el build. Si termina en `-dirty`, **no** es una versión publicada (abajo) |
| `dataplane:` | La versión de VPP |                          |
| `plugin:` | La versión del **dataplane que está cargado ahora**, leída del propio equipo | Normal: igual a la primera línea. Distinta: falta un reboot después de una actualización (abajo) |
| `api:` | Cómo habla esta sesión con el dataplane | `one connection (vpp_papi)` es lo normal. `vat2, a process per message` funciona, es bastante más lento por mensaje, y viene con el motivo debajo |
| `routing:` | La versión de FRR |                          |
| `daemons:` | Los daemons de enrutamiento que corren y los detenidos, por nombre | Un daemon detenido recibe la configuración que depende de él y no llega a ningún lado |
| `uptime:` | Después de los daemons: el tiempo en línea del equipo y del dataplane |                          |

# Los daemons detenidos

La línea de los daemons dice qué hacer: habilite el daemon en `/etc/frr/daemons` y reinicie `frr`.

* Si el que está detenido es uno de los que el propio FRR levanta solo, el mensaje es otro. En ese caso FRR no terminó de levantar, y editar `/etc/frr/daemons` no cambia nada.
* Los detenidos aparecen **por nombre**, y no como ausencia en la lista de los que corren. Quien llega aquí viene de un mensaje que citó **un** daemon, y buscar una palabra que no está ahí es exactamente como se saca la conclusión equivocada.

## Cuando FRR no responde

La pantalla lo dice, y no "ningún daemon corriendo":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

Son fallas distintas, con correcciones distintas:

| Lo que pasa | Corrección |
|-------------|------------|
| FRR no responde: el plano de control está caído | Levantar FRR (`systemctl status frr` y el journal dicen por qué cayó) |
| FRR responde sin nada levantado: los daemons nunca se habilitaron | Editar `/etc/frr/daemons` |

Leer la primera como la segunda lo lleva a editar un archivo en un equipo que no lo habría leído.

# Qué build está reenviando de verdad

La línea `plugin:` es la versión del **dataplane cargado ahora**. La primera línea, `Prisma Routing`, es la de lo que está en disco. En la inmensa mayoría de los casos las dos son iguales, y el equipo no dice nada más.

Se separan en un momento previsible: **entre una actualización y el próximo arranque**. Actualizar cambia el dataplane en disco y **no reinicia** el dataplane que está corriendo, a propósito, porque reiniciarlo hace caer todas las sesiones del equipo. Hasta el reboot, la VTY, el autotest y el colector ya son la versión nueva, y quien traduce paquetes todavía es la antigua. La pantalla lo dice:

```
prisma> show version
Prisma Routing 0.68.0 (9f8e7d6)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
             this is the build the dataplane was loaded with at the last boot,
             and it is not the Prisma Routing build above. An upgrade replaces
             bpa_plugin.so on disk and does not restart the dataplane, so until
             this box is rebooted, or 'system dataplane restart' is run, it
             goes on translating with the old one - and both of those end every
             session it is carrying.
```

No es un defecto, es un estado, y es un estado que **usted elige cuándo terminar**.


:::warning
Reiniciar el dataplane, por reboot o con el comando que cita el propio mensaje, carga la versión nueva y **hace caer todas las sesiones traducidas** en el momento en que se da el comando. Por eso el equipo informa y no actúa solo: es una ventana de mantenimiento, no una tarea de rutina.

:::

**Sufijo** `**-dirty**`**.** Si el sufijo entre paréntesis termina en `-dirty`, ese build **no** es una versión publicada: salió de un árbol con cambios sin commit. Esto tiene que aparecer antes de que cualquier investigación empiece por el camino equivocado.

## Cuando el dataplane no responde

La línea lo dice, y no "sin plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

Si el dataplane responde estando levantado **sin el plugin de CGNAT cargado**, el mensaje es otro, porque la corrección es otra: en ese caso el equipo reenvía y no traduce nada.

# Lo que esta pantalla no verifica

La comparación de arriba es entre **dos** archivos: el que está en disco y el que cargó el dataplane. La línea `Prisma Routing` es una frase sobre unos treinta archivos, y los otros veintiocho no se verifican aquí, a propósito: `show version` se ejecuta todo el tiempo, y rehacer la cuenta cada vez saldría caro para decir que todo está bien.

Quien los verifica todos es el **autotest de arranque**, una vez por arranque, contra la lista que la instalación dejó en el equipo. Si algún archivo no es de la versión que informa el equipo, es ahí donde aparece, con el nombre del archivo. La página [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) describe esa línea y qué hacer con ella.

# Ver también

* [show hardware y show version](/s/wiki-es/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g) — la visión general
* [Los demás show: sistema y versiones](/s/wiki-es/doc/los-demas-show-sistema-y-versiones-DhdtA65wfX) — `show system uptime` y los demás comandos de sistema
