# Instalación del appliance

La ISO es un **medio de instalación**, no un appliance para uso directo. Arranca sin ninguna credencial, ejecuta el producto para inspección y ofrece un comando que la convierte en una máquina con dueño.


:::info
**¿Dónde va a correr el equipo?** Antes de instalar, siga la guía de su caso, en pasos cortos: [¿Servidor físico o máquina virtual?](/s/wiki-es/doc/servidor-fisico-o-maquina-virtual-07Hi44MHHf) · [Instalar en un servidor físico](/s/wiki-es/doc/instalar-en-un-servidor-fisico-jOdoIEZ5f6) · [Instalar en una VM de Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os)

:::

La ISO está en <https://prismarouting.com.br/releases/>, en la carpeta de la versión, con el `sha256` al lado. No todas las versiones traen ISO: las que solo traen el paquete de actualización son correcciones que se aplican sobre un equipo ya instalado. Por eso la carpeta <https://prismarouting.com.br/releases/latest/> ofrece **dos** cosas, cada una con su `sha256`: la **ISO más reciente** (`prisma-routing-<versión>.iso`), que es la que se graba para una máquina nueva, y el **paquete de actualización más reciente** (`prisma-routing-<versión>-upgrade.tar.gz`), que es el que se aplica después. Después de una versión solo de corrección, las dos tienen números diferentes, y eso es lo esperado: la ISO es de la última versión completa y el paquete es de la corrección más reciente.

Para una máquina nueva, descargue la ISO de `latest/` y verifíquela antes de grabarla: `sha256sum -c prisma-routing-<versión>.iso.sha256` tiene que responder `OK`. Una vez instalado, lleve el equipo a la versión más reciente desde la propia VTY:

```
prisma> system upgrade
prisma> system upgrade <versión>
```

Sin versión, solo dice qué versión ejecuta el equipo y cuál es la más reciente publicada. Con versión, descarga el paquete del directorio público, rechaza el paquete si no coincide con el `sha256` y lo aplica. El resto, incluido el `save` antes del próximo reinicio, está en [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF).

```mermaid
flowchart TD
    A["arranque desde la ISO"] --> B["VTY del medio de instalación"]
    B --> C["escribir <code>install</code>"]
    C --> D["elegir el disco<br/><i>menú por letras, el mayor primero<br/>el disco de arranque nunca aparece</i>"]
    D --> E["hostname · zona horaria · volumen de log<br/>espejo · red de gestión · contraseña de root"]
    E --> F{"confirmar con la palabra<br/><code>yes</code>"}
    F -->|"Enter o y no valen"| F
    F -->|yes| G["escribe en el disco"]
    G --> H["reiniciar sin el medio"]
```


:::info
No se escribe ningún byte antes de que **todas** las respuestas estén recopiladas y sean válidas.

:::

## Cómo instalar

Arranque desde la ISO. La consola cae directo en la VTY, justo debajo del nombre del producto:

```
Prisma Routing VTY <versión>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Consola serial o monitor, da lo mismo.** El menú de GRUB aparece en el video y en el puerto serial (ttyS0, 115200 8N1), y toda entrada arranca con `console=tty0 console=ttyS0,115200`, las mismas palabras que recibe el equipo instalado. El informe del self-test y una instalación desatendida salen por la serial; el monitor sigue mostrando los mensajes del kernel y la VTY en tty1. Hasta la 0.152.x el medio no tenía ningún `console=`, y una máquina a la que se accedía solo por serial quedaba muda hasta que alguien editara la línea de GRUB a mano.

**En una máquina virtual, el agente del hipervisor ya viene instalado.** Desde la 0.156.0 el medio instala `qemu-guest-agent`, porque la mayoría de los equipos corre como VM en un Proxmox u otro KVM: con el canal del agente habilitado en la VM (`agent: 1` en Proxmox), el hipervisor puede apagar el equipo a través de él, congelar el disco para un backup y mostrar sus direcciones. El agente solo arranca cuando ese canal existe, así que en un servidor físico nada cambia. Un equipo instalado con un medio anterior y llevado a la versión nueva con `system upgrade` **no** lo recibe, porque el paquete de actualización no trae paquetes del sistema: instálelo con `apt-get install qemu-guest-agent` desde una shell de administrador (`start shell`).

El comando `install` existe en la VTY **solo cuando la máquina se está ejecutando desde el medio**. En un appliance ya instalado no está en el árbol de comandos y el instalador se niega a ejecutarse: un comando que sobrescribe el disco no debe quedar a un TAB de distancia de `interface` en un router en producción.

## Elección del disco

Los discos aparecen en una lista con letras, **el mayor primero**, con tamaño y modelo. El predeterminado (Enter) es el mayor, porque es el disco que alguien colocó en la máquina para alojar el sistema; el pendrive de 32 GB usado en el arranque no lo es.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Dos garantías:

* **El medio desde el que arrancó el sistema nunca aparece en la lista.** Es justamente el disco que alguien apurado elige, y sobrescribirlo falla a mitad de camino dejando los dos sistemas inutilizables.
* **Una ruta de dispositivo se sigue aceptando.** Los scripts tienen rutas y las personas tienen hábitos.

La confirmación repite el disco con tamaño y modelo, y se responde con la palabra `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```

Un Enter vacío no es una respuesta. `y` tampoco. **Un disco no se puede destruir manteniendo presionada la tecla Enter.**

La red y los registros de la instalación tienen página propia:

| Página | Qué trae |
|--------|----------|
| [Instalación: la red de gestión](/s/wiki/doc/instalacion-la-red-de-gestion-1ZyoZ15vyW) | la red de gestión y el aviso del medio antiguo |
| [Instalación: registros, espejo en dos discos e instalación desatendida](/s/wiki/doc/instalacion-registros-espejo-en-dos-discos-e-instalacion-desatendida-KSpTqspkA2) | el volumen de log, el espejo y la instalación sin preguntas |

## Todo se pregunta antes de cualquier escritura

| Pregunta | Se rechaza cuando |
|----------|-------------------|
| Disco de destino | no es un dispositivo de bloques, o es el medio desde el que arrancó el sistema |
| Hostname | contiene caracteres que un hostname no puede tener |
| Zona horaria | esa zona no existe en `/usr/share/zoneinfo` |
| Gigabytes del volumen de log | no es un número entero, es menor que 1 GB, o dejaría al sistema con menos de 8 GB |
| Disco del espejo | es el disco de destino, el medio de arranque, una partición, o es demasiado pequeño para el volumen de log |
| Placa de gestión | esta máquina no tiene una placa con ese nombre |
| Dirección de gestión | no es `dhcp`, no es `none` y no es una dirección con prefijo entre 1 y 32 |
| Gateway  | no es una dirección, no está en la subred de la dirección, o vino junto con `dhcp` |
| Contraseña de root | está vacía, o las dos entradas no coinciden |

No se escribe ningún byte en el disco antes de que todas las respuestas estén recopiladas y sean válidas.

# Cómo verificarlo

Después del primer arranque sin el medio:

* la consola muestra el informe del self-test, **sin ninguna línea** `**[FAIL]**`;
* entre ellas, `binary API registered, so pools can be configured`: sin ella el equipo enruta y responde, pero no se puede crear ningún pool;
* si respondió una placa de gestión, una línea `managed on <placa>` con la dirección debajo - es por ahí que usted llega al equipo sin volver a la consola; si respondió `none`, la línea `[info] no management network was asked for at install time`;
* `the dataplane runs in a container on this box` y `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table`: el equipo instalado ejecuta en contenedores el dataplane, el enrutamiento, el plano de gestión (donde está la VTY) y el exportador de registros del CGNAT; el plano de gestión habla con el sistema por una red interna en `128.0.0.0/8` que queda en una tabla de rutas propia: las direcciones reales en `128.x` siguen siendo alcanzables, por el equipo y por los suscriptores;
* `show version` responde con la versión de Prisma Routing, del dataplane y del enrutamiento;
* usted puede entrar con la contraseña definida durante la instalación.

El medio de cada versión se instala en disco y se arranca sin el medio antes de publicarse: arrancar la imagen live prueba que arranca, no que produce un appliance que funciona.


:::success
Self-test **sin** `**[FAIL]**` y `show version` respondiendo: la instalación es válida. "Listo" por sí solo no basta: es la línea de la API binaria la que dice que se puede crear un pool. El siguiente paso es [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

:::

# Vea también

* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — dónde cae usted al entrar, y quién puede qué
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — la máquina y el disco antes de instalar
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — después de instalarlo
