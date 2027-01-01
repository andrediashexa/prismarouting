# Los demás show: sistema y versiones

Esta página lista los `show` que describen la máquina: CPU, memoria, placas, gestión, carga, tiempo en línea y versiones. Úsela para verificar si el equipo está ajustado como usted lo configuró y qué está vigente en este arranque.


:::info
**En pocas palabras:** varios de estos comandos muestran dos cosas lado a lado: **lo configurado** (lo que vale a partir del próximo arranque) y **lo vigente** en este arranque. Cuando los dos difieren, es porque falta un arranque.

:::

# Ejemplo

```
prisma> show system uptime
```

Muestra desde cuándo están en línea el equipo, el dataplane (VPP) y el enrutamiento (FRR), y por qué arrancó el dataplane la última vez, en la línea `started by:`.

# CPU, memoria y placas

| Comando | Muestra |
|---------|---------|
| `show system cpu` | Qué núcleos hacen qué: lo configurado y lo vigente |
| `show system cpu cores` | Cada CPU lógica, una por línea: socket, núcleo, nodo NUMA, hermanos de HT, el plano al que sirve en este arranque (plano de control, thread principal, worker N o ninguno) y qué tan ocupada está, con el steal aparte, medido en un segundo |
| `show system memory` | La RAM por rol: lo configurado y lo vigente |
| `show system hardware` | Los ajustes de las placas: los módulos SFP+ que `ixgbe` no lista y el anillo de recepción y de transmisión, con lo que acepta la placa instalada; lo configurado, que vale a partir del próximo arranque, y lo que tiene este arranque |

**Cómo leer** `**show system cpu cores**`**:** una CPU donde un thread de VPP hace polling marca `polling`. Aparece cerca del 100% ocupada sin importar lo que reenvíe. En un worker, el busy del propio VPP aparece al lado, y esa es la carga real.

Algunos términos: un **worker** es un thread del dataplane que reenvía paquetes. **Polling** es el worker preguntándole a la placa todo el tiempo si llegó un paquete; por eso la CPU parece siempre llena. El **steal** es el tiempo que el hipervisor le quitó a la máquina virtual.

# Carga y ajuste

| Comando | Muestra |
|---------|---------|
| `show system load [seconds <1-60>]` | Qué tan cargado está el reenvío, por worker del dataplane, en una ventana de algunos segundos (5 por defecto). Vea [show system load](/s/wiki-es/doc/show-system-load-cuanto-falta-para-el-limite-BpX7r5SOAs) |
| `show system tuning advice [seconds <1-60>] [host-topology]` | El ajuste de este equipo juzgado por lo que tiene y mide en una ventana de algunos segundos (5 por defecto): cada hallazgo con la medida, el límite y el porqué, y qué cambiar, en el equipo y, en una máquina virtual, en el host. No cambia nada |
| `show traffic by-set` | El tráfico contado por conjunto de prefijos que definió el cliente de la API. Vea [show traffic by-set](/s/wiki-es/doc/show-traffic-by-set-el-trafico-por-contenido-b8ijhrQ7Ys) |

# Gestión y registro

| Comando | Muestra |
|---------|---------|
| `show system management` | En qué VRF está la gestión del equipo: lo configurado y lo que el host tiene vigente (las reglas, los servicios que atienden en esa VRF y las interfaces en ella). El paso a paso está en [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) |
| `show system logging` | Adónde va el registro de eventos del equipo: cada destino syslog configurado en `system` > `logging` y si el vigilante está logrando entregar (`sending`, `not reached: <motivo>`), con cuántos eventos ya envió |

# Tiempo en línea, versiones y licencia

| Comando | Muestra |
|---------|---------|
| `show system uptime` | Desde cuándo están en línea el equipo, el dataplane (VPP) y el enrutamiento (FRR), el motivo del último arranque cuando se registró (`system reboot by <conta>`; si no, `not recorded`) y cuándo se instaló la versión |
| `show version` | Las versiones de Prisma Routing, de VPP y de FRR, **qué build es el dataplane cargado**, **qué daemons de enrutamiento están corriendo** y una línea `uptime` con el tiempo del equipo y del dataplane. Vea [show hardware y show version](/s/wiki-es/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g) |
| `show license` | La licencia del software: libre (GPL-3.0-or-later), sin clave que comprar ni licencia para correrlo, dónde está el código y el enlace para quien quiera hacer una donación al mantenedor |

**Cómo leer** `**show system uptime**`**:** un dataplane más nuevo que el equipo aparece como `restarted after the boot`. Desde la 0.151.14, la línea `started by:` dice **por qué**, tal como lo registró el equipo:

* el arranque;
* un `system dataplane restart`;
* una actualización;
* o `nothing recorded: unexpected`, cuando nada en el equipo lo pidió. Ese es el caso que hay que investigar.

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
