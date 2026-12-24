# Servicios y orden de arranque

Los servicios del equipo, el orden en que suben y cómo ver cada uno. Esta página forma parte de [Operación y diagnóstico](/s/wiki/doc/operacion-y-diagnostico-iHMcBJQ91I).

# Servicios y orden de arranque

**Desde la 0.117.0 el dataplane y el enrutamiento corren en contenedores.** El equipo instalado habilita `prisma-routing-containers.service` y deshabilita `vpp.service` y `frr.service` — los tres no pueden correr juntos, porque se disputan los mismos sockets, las mismas hugepages y la misma placa.

```mermaid
flowchart LR
    T["prisma-routing-tune<br/><i>isolcpus, hugepages, bind de la placa</i>"] -->|Before| C["prisma-routing-containers<br/><i>vpp + frr en contenedores</i>"]
    C --> H["prisma-routing.service<br/><i>aplica la config guardada</i>"]
    H --> S["prisma-routing-selftest<br/><i>informe en la consola</i>"]
    W["card-watch.timer<br/><i>cada 5s</i>"] -.->|si el dataplane se rinde| C
```

| Servicio | Función |
|----------|---------|
| `prisma-routing-tune` | tuning de arranque (isolcpus, hugepages); corre en **cada** arranque, sin centinela, y de nuevo en cada `system dataplane restart` |
| `prisma-routing-containers` | levanta el dataplane, el enrutamiento, el plano de gestión (la VTY), el exportador de los registros de CGNAT y, con PPPoE configurado, el plano de control del PPPoE como contenedores |
| `prisma-routing-doors` | ejecuta en el host lo que pide la VTY (cuentas, sshd, SNMP, reboot), solo en las formas que conoce; cada pedido se convierte en una línea en el journal. Los cambios son de root; actualización, reinicio, apagado y reinicio del dataplane también de quien tiene `operator`; las preguntas que solo leen, de cualquier cuenta |
| `prisma-routing-card-watch.timer` | cada 5 segundos: devuelve la configuración a un dataplane que Docker levantó de nuevo después de una caída, y detecta un dataplane que Docker dejó de intentar reiniciar, anota el motivo y devuelve la placa al kernel |
| `prisma-routing-backplane` | la red interna propia de los contenedores, en una VRF separada, que no se filtra a la tabla principal |
| `prisma-routing.service` | aplica la configuración guardada (`prismash --load`) |
| `prisma-routing-selftest` | verifica e informa en la consola |

**La VTY corre en el contenedor de gestión** (`prisma-routing_mgmt_1`). El login cae en ella con el propio usuario y los propios grupos, así que el rol de cada cuenta es el mismo de antes. El contenedor solo tiene una red interna propia, que alcanza el host y nada más allá de él, y lee del host, en solo lectura, lo que la VTY necesita saber del equipo: las placas, las rutas, los núcleos, si el equipo está en el medio de instalación. Lo que actúa en el host pasa por el host: `ping`, `traceroute` y `mtr` salen por la red del host; `install`, `system upgrade` y `system dataplane restart` corren en la VTY del host, en la misma terminal (para una cuenta con `operator` que no es root, la actualización y el reinicio del dataplane corren en el host como una unidad propia, y la VTY muestra lo que ella escribe); `start shell` abre un shell en el host, y solo para `root` y para cuentas con el rol `administrator` - cualquier otra cuenta recibe el rechazo, y un comando que pase por `ssh` lo ejecuta la VTY, con su rol, y no un shell. Si el contenedor no está en línea, la VTY corre en el host, y nadie queda bloqueado afuera. Para volver la VTY al host en un equipo: `touch /etc/prisma-routing/vty-on-host`.

```
docker ps --format "{{.Names}} {{.Status}}"
```

En un equipo sano, la lista trae `prisma-routing_vpp_1` (el dataplane), `prisma-routing_frr_1` (el enrutamiento), `prisma-routing_mgmt_1` (la VTY) y `prisma-routing_logger_1` (el exportador de los registros de CGNAT por TCP, syslog y UDP), todos `Up`; con PPPoE configurado, también `prisma-routing_bng_1`. Sin el `logger` el equipo sigue registrando: el propio dataplane vuelve a enviar los registros, y `show cgnat logging` dice quién está enviando.

Antes de que compose vea el archivo, la unit hace tres cosas, y cada una existe porque un equipo que se saltó esa etapa arrancó mal:


1. **carga las imágenes** que trajo el medio (`/usr/lib/prisma-routing/images.tar.gz`) y escribe la tag encontrada donde compose la lee — sin eso el equipo le pediría una imagen a un registry, y un appliance no tiene ruta hacia ninguno;
2. **escribe el nodo de device de la placa** que vinculó este arranque, porque cuál nodo es depende del driver que el equipo logró usar;
3. después de arrancar, **entrega el segmento de la API binaria al grupo** `vpp`, que es lo que permite que una cuenta de operador configure el equipo.

### Cuando el dataplane se rindió

El dataplane en contenedor intenta arrancar cinco veces. Después de eso Docker se rinde, y cada 5 segundos el vigilante verifica: si encuentra el dataplane detenido, **anota por qué** — el estado del contenedor, el código de salida y las últimas ochenta líneas que escribió el dataplane — en `/var/log/prisma-routing/why-the-dataplane-stopped`, y solo entonces devuelve la placa al kernel, una vez por arranque.

El mismo vigilante se ocupa de dos casos antes de ese. Un dataplane que se cayó y que Docker levantó de nuevo vuelve sin ninguna configuración, y el vigilante le pone la configuración vigente, algunos segundos después. Y un dataplane que salió solo con status 0, sin que nadie lo mandara (Docker no reinicia ese), se inicia de nuevo, hasta cinco veces por arranque.

Ese archivo es lo primero que hay que leer en un equipo que arrancó sin reenviar. Reiniciar el equipo borra el log del contenedor, y el archivo queda justamente porque reiniciar es lo primero que hace cualquiera. Cuando existe, la VTY y el autotest de arranque apuntan a él en lugar de mandar a consultar el log del contenedor, que en ese equipo está vacío.

Dos decisiones que vale la pena entender:

* **Ninguna unit “arrastra” un dataplane.** `Requires=` y `Wants=` *inician* lo que nombran: en un equipo con contenedores eso levantaría un segundo dataplane al lado del que está corriendo. Lo que existe es `After=`, que solo ordena.
* **No existe** `**ExecStop**` **que borre configuración.** La configuración vive en VPP. Detener el servicio **no** borra pools de producción — eliminar un pool es una acción del operador, desde la VTY.

### Volver a las units

Dos comandos, y el equipo sigue respondiendo por la placa después de ellos:

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

Estos dos comandos se recorren en cada release, en un equipo instalado de verdad, que después se verifica: vuelve a responder por la placa y vuelve a aplicar la configuración guardada en el arranque. Un camino de vuelta que nadie recorrió no es un camino de vuelta.

`prisma-routing.service` espera a que el dataplane **acepte comandos** antes de aplicar configuración: el contenedor se crea antes de que el VPP dentro de él esté sirviendo — y, en las units, systemd considera iniciado el `vpp.service` apenas arranca el proceso. En ambos casos el socket de la CLI y los plugins tardan un poco más, y aplicar antes de eso falla de forma intermitente.

Esa espera **se explica en la consola**, que es donde está la persona:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

Tres desenlaces, dichos de formas distintas: una espera lo bastante corta para que nadie la note **no dice nada**; una que termina normalmente **no deja advertencia**; y un agotamiento del tiempo dice lo que costó — *la configuración de CGNAT NO fue aplicada*.


:::info
El límite de 60 segundos es generoso a propósito: el VPP responde en 5 a 21 segundos en una VM sin hugepages y con un worker, y un equipo con 32 GB de hugepages y dieciséis workers tarda más.

:::

El tuning corre en cada arranque justamente para que un cambio en `tune.env` o un cambio de NIC se respete.

### `rx queues`: lo que la placa abrió, y no solo lo que se pidió

El autotest de arranque lee, del dataplane en ejecución, cuántas colas de recepción abrió realmente cada placa, y lo compara con lo que el ajuste de arranque pidió para esa placa:

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` es lo que la placa abrió y el máximo que tiene; el nombre es el que el dataplane le da a la placa, que es el nombre que tenía en Linux. Cuando lo abierto difiere de lo pedido, la línea se convierte en advertencia y dice por qué importa:

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

El ajuste de arranque dimensiona los workers según el procesador y pide una cola por worker, limitado a lo que informó la placa. Cada cola se entrega a un worker: una placa con menos colas que las pedidas entrega las que tiene, solo ese número de workers recibe de ella, y los demás no reciben nada de esa placa. El equipo reenvía, pero con una fracción de lo que podría hacer el procesador.

Hay un caso peor: el driver rechaza la placa y no abre ninguna cola, aunque el dataplane todavía liste la cantidad con la que fue configurada. El autotest lee el estado del driver junto con la cantidad y lo trata como falla, no como cola abierta:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

Esa misma placa aparece como interfaz en estado `error`, algunas líneas más abajo.

La palabra `requested` queda solo para el equipo en el que no se pudo leer nada. El número es lo que se **pidió**, y la línea de abajo dice que es solo eso:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

En un equipo que no entregó ninguna placa al dataplane, y por eso no pidió nada, la línea lo dice por extenso en lugar de salir vacía:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

En ese mismo arranque, lo que el equipo **pidió** y lo que **recibió** se verifican uno contra otro — y lo que se lee de vuelta es lo que el **kernel** está haciendo, no lo que pidió el archivo generado. Un parámetro puede perderse en tres lugares: el `update-grub` no corrió, el equipo no se reinició desde entonces, o el kernel lo vio y lo rechazó. Un appliance que se dice ajustado cuando el kernel no aceptó el parámetro es peor que uno que no dice nada.

Son **cuatro** respuestas por regla, y ninguna se confunde con otra:

| Línea en el autotest | Qué significa |
|----------------------|---------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | todo lo que se podía verificar está vigente, y dice cuántas reglas fueron |
| `[warn] requested and NOT in effect: isolcpus` | se pidió y el kernel no lo está haciendo. La línea de abajo dice qué está haciendo en su lugar |
| `[info] cannot be read on this box: nohz_full` | este equipo no expone forma de leer si se aplicó. No es "se aplicó" ni "no se aplicó" |
| `[info] not requested on this box: 99-prisma-routing.conf` | nadie pidió ese ajuste aquí. Un equipo deliberado no puede tener la cara de un equipo roto |

Medido en un equipo cuyo kernel rechazó el aislamiento:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

La línea verde **no sale** al lado de una regla rechazada: un equipo con la mitad del ajuste en el suelo no es un equipo ajustado. Y dos reglas caen en `cannot be read` en hardware real — el `rcu_nocbs`, que no tiene lectura fuera de un debugfs solo de root, y la lista de CPUs del `irqbalance`, que queda en el entorno del daemon.

Otras tres líneas vale la pena reconocer en la consola:

| Lo que aparece | Qué significa |
|----------------|---------------|
| `deep C-states left enabled on purpose` | usted puso `PRISMA_LOW_LATENCY=0` y el equipo está haciendo lo que se le indicó. No es advertencia |
| `booted a command line older than that file` | `tune.env` se editó y el equipo todavía no se reinició desde entonces. Reinicie para que tenga efecto |
| `the kernel exposes no idle-state driver` | en una máquina virtual no hay estado de energía que desactivar, así que ese ajuste no cambia nada allí |

Un valor que el equipo no acepta en `tune.env` también aparece ahí, con los valores que sí acepta en su lugar. Lo que acepta cada variable está en *Dimensionamiento y requisitos*.

### Cuando se perdió toda la línea de arranque, es **una** línea

Si el archivo generado pide once parámetros y el arranque no trajo ninguno, eso es un solo hecho sobre el equipo — el `update-grub` no corrió, o no se reinició desde entonces — y no once hechos. El autotest lo dice una vez:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Once copias de la misma frase en una consola de ochenta columnas son veintidós líneas empujando todo lo demás fuera de la pantalla, y una pantalla que no cabe es una pantalla que nadie lee.

### Y cuando el propio verificador no está

Dos líneas separan *"el ajuste no se aplicó"* de *"nadie pudo verificar"*:

| Línea en el autotest | Qué significa |
|----------------------|---------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | no hay verificador en este equipo. No se midió nada |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | el verificador está y no respondió. Tampoco se midió |

Ninguna de las dos dice que el ajuste está vigente, y ninguna dice que no lo está. Un equipo **no medido** y un equipo **verificado y bueno** no pueden tener la misma cara en la pantalla, que es lo que una ausencia de línea haría con los dos.

Existe además una quinta respuesta que un equipo entregado no debería ver:

```
  [warn] no way to read back a parameter this box sets: <parámetro>
```

Quiere decir que el equipo escribe un parámetro para el que no existe lectura de vuelta — o sea, algo que pide y nunca va a poder verificar. Si aparece, lo que está pasando es que el equipo ganó un ajuste nuevo sin ganar su verificador.

# Ver también

* [Operación y diagnóstico](/s/wiki/doc/operacion-y-diagnostico-iHMcBJQ91I) — la página que reúne este tema
