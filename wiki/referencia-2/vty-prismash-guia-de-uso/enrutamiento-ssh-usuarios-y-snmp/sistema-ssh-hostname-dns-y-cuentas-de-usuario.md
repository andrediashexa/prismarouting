# Sistema, SSH, hostname, DNS y cuentas de usuario

La placa entregada al dataplane, el acceso por SSH, el nombre del equipo, el DNS y las cuentas. Esta página forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# Sistema: la placa entregada al dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `interface <placa>` | `system` > `dataplane` | entrega esta placa, por el nombre que le da **Linux**, al dataplane en su próximo inicio; un nombre que Linux no tiene se rechaza con la lista de los que tiene |
| `no interface` | `system` > `dataplane` | el equipo deja de tomar placas en el próximo inicio del dataplane |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | los núcleos por rol |
| `control-plane`, `buffers` | `system` > `memory` | la memoria por rol |
| `unsupported-sfp allow` | `system` > `hardware` | la placa ixgbe (X520 y familia) acepta un módulo SFP+ que Intel no homologó; `no unsupported-sfp` vuelve al valor por defecto, que rechaza |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | el anillo de recepción y el de transmisión de cada cola de la placa, en descriptores (por defecto 1024); el equipo rechaza lo que la placa instalada no acepta; `no rx-ring` y `no tx-ring` vuelven al valor por defecto |
| `host <dirección> [...]` | `system` > `logging` | envía el registro de eventos del equipo a un syslog; vale **en el commit** (vea más abajo) |
| `vrf <nombre>` | `system` > `management` | los servicios del propio equipo pasan a vivir en la VRF de gestión; vale **en el commit** (vea más abajo) |

Todas, menos `logging` y `management`, valen a partir del próximo arranque o del próximo inicio del dataplane: `commit` graba la elección y **no reinicia nada**. `cpu` y `memory` se explican en [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd), y la elección de la placa en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

## Módulo SFP+ no homologado en una placa ixgbe

El driver `ixgbe` (Intel X520, X540, X550 y familia) rechaza la placa completa cuando el módulo SFP+ no está en su lista. La placa desaparece de Linux y no llega al dataplane, y el journal del arranque dice:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

Con un módulo de terceros, que es común, o con un módulo que a veces se lee mal, active la aceptación:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

Vale a partir del próximo arranque: el equipo pone `ixgbe.allow_unsupported_sfp=1` en la línea de comandos del kernel, que el driver lee cuando carga. `show system hardware` muestra lo que está configurado y lo que tiene el arranque actual. Intel advierte que un módulo que no probó puede ser inestable; por eso viene desactivado.

## El anillo de la placa: `rx-ring` y `tx-ring`

Cada cola de cada placa tiene un anillo de recepción y uno de transmisión, medidos en descriptores: cuántos paquetes guarda la placa mientras el dataplane aún no los busca (RX) o mientras ella aún no puede enviarlos (TX). El valor por defecto del driver es 1024. Un anillo mayor absorbe ráfagas cortas a costa de un poco de memoria, y es lo primero que se prueba cuando el `rx-miss` o el `tx-error` de `show interface` crecen sin que el enlace esté saturado.

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

Lo que un anillo acepta depende de la placa, y el equipo sabe cuál tiene. Un número que la placa instalada no acepta se rechaza en el acto, diciendo lo que sí acepta:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Placa | Lo que acepta el anillo |
|-------|-------------------------|
| Intel X520, X540, X550 y familia (`ixgbe`) | de 64 a 8192, múltiplo de 8 |
| Intel X710, XL710 y familia (`i40e`) | de 64 a 8160, múltiplo de 32 |
| Mellanox ConnectX (`mlx5`) | potencia de 2, de 64 hasta el máximo que informa el firmware de la placa |

Con más de una placa entregada al dataplane, el número vale para todas, y el equipo aplica el límite de la más restrictiva. Una placa que la tabla no conoce se trata con lo que aceptan todas las familias, una potencia de 2 de 64 a 4096, y la pantalla dice que no la conoce.

El anillo se lee cuando el dataplane arranca, así que vale a partir del próximo arranque: el `commit` graba el número y **no reinicia nada**. Solo vale si el archivo se guarda: el arranque reaplica el archivo guardado, y un archivo que no tiene el anillo lo deshace. Ejecute `save` antes de reiniciar; el `commit` avisa cuando falta. Reiniciar el dataplane detiene el reenvío y descarta el bloque de puertos y las sesiones de **todos** los abonados; hágalo en una ventana. `show system hardware` dice qué placas tomó el dataplane, qué acepta cada una y qué está configurado:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

Para saber si el anillo mayor ayudó, compare la **tasa** del `tx-error` (cuánto subió, dividido por los paquetes enviados en el mismo intervalo) antes y después, a la misma hora de tráfico. El contador solo crece y por sí solo no dice nada.

## A dónde va el registro de eventos: `system` > `logging`

La tarea completa, con cómo verificarla, está en [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb).

Lo que muestra `show log` — commits, reinicios con su causa, enlaces, módulos, sesiones BGP y BFD, pools sin bloques, logins — va también a hasta cuatro colectores syslog:

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```

| Opción | Por defecto | Qué hace |
|--------|-------------|----------|
| `port <n>` | 514 en UDP, 601 en TCP | el puerto del colector |
| `protocol udp\|tcp` | `udp`       | UDP: un datagrama por evento. TCP: un flujo, con el encuadre por conteo de octetos (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (todo) | el nivel mínimo enviado: ese y los más graves |
| `source-address <dirección>` | la de la ruta | la dirección de origen |
| `vrf <nombre>` | la tabla por defecto | la VRF por donde sale; tiene que ser un `vrf <nombre> table <n>` de la configuración |

`no host <dirección>` deja de enviar a él; un segundo `host` con la misma dirección reemplaza al primero. El colector es una **dirección**, nunca un nombre: un equipo cuyo DNS cayó es justamente el que más necesita enviar los eventos. Vale en el `commit`, sin reiniciar nada.

Cada evento sale en RFC 5424, facility `daemon`, con el tipo del evento (`LINK`, `BGP`, `COMMIT`...) en el MSGID y los campos como datos estructurados:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

**No se pierde nada si el colector TCP cae.** Quien envía es el vigilante de eventos del equipo, a partir del propio `events.log`, que sirve de cola: cada destino guarda hasta dónde ya envió, y lo que esperó se envía cuando el colector vuelve — sin repetir —, incluso después de reiniciar el vigilante o el equipo. `show system logging` muestra cada destino y si está llegando:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

**No lo confunda con la exportación del CGNAT.** `nat` > `cgnat` > `logging syslog` envía los registros de quién usó qué puerto público, para orden judicial, y sigue igual. Son dos configuraciones y dos flujos separados — uno no lleva las líneas del otro — y deben ir a colectores distintos.

## La gestión en una VRF propia: `system` > `management`

Desde la 0.152.4, la gestión puede vivir en una VRF propia, para que la tabla principal quede libre para la default de los suscriptores mientras SSH, la API y SNMP siguen alcanzables por el gateway de gestión. La placa de gestión entra en una VRF como cualquier interfaz, con sus rutas en el bloque `vrf <nombre>`, y `system` > `management` > `vrf <nombre>` hace que los servicios del propio equipo la sigan: sin él, la placa queda en la VRF y el equipo **no** responde por ella. Con él, SSH, la API y SNMP responden en las direcciones de la VRF, y lo que el propio equipo origina - DNS, NTP, las descargas de `system upgrade`, las notificaciones SNMP, `system` > `logging` - sale por las rutas de gestión, salvo que la tabla principal tenga una ruta específica al destino. IPFIX por UDP, que envía el dataplane, sigue saliendo por la tabla principal.

Vale en el `commit` y de nuevo en cada arranque. `commit check` rechaza una VRF que la configuración no crea con `vrf <nombre> table <n>` y, en el commit que la activa, una VRF sin ninguna interfaz. `show system management` muestra la VRF configurada y lo que el sistema tiene en vigor. El ejemplo completo, y el caso de la placa de gestión que solo tiene Linux (la virtio de una máquina virtual), están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).


:::warning
**Use** `**commit confirmed**`**.** Si la sesión que hizo el commit pierde el acceso, nadie confirma, y el rollback saca la placa de la VRF y devuelve la gestión a la tabla principal. Sacar la gestión de la VRF termina las sesiones SSH abiertas por ella; el equipo atiende las nuevas por la tabla principal.

:::

# SSH

```
configure
 ssh port <1-65535>
 ssh listen-address <dirección> [<dirección> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| Valor de `permit-root-login` | Significado |
|----------------------------|-------------|
| `yes`                      | contraseña o clave |
| `no`                       | de ninguna manera |
| `prohibit-password`        | solo clave  |
| `forced-commands-only`     | solo comandos forzados |

| Ajuste | Por defecto |
|--------|-------------|
| `ssh port` | `22`        |
| `ssh listen-address` | `0.0.0.0 [::]` (todas las direcciones, IPv4 e IPv6) |
| `ssh permit-root-login` | `prohibit-password` |
| `ssh password-authentication` | `yes`       |

`listen-address` tiene que ser una dirección: cualquier otra cosa se rechaza en el prompt, porque SSH rechazaría su propio archivo y no se levantaría — en un equipo cuyo otro camino es un cable serial.

**Desde la versión 0.152.5,** `**ssh listen-address**` **acepta una lista**, IPv4 e IPv6 juntos, como `snmp listen-address` y `api listen-address` desde la 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

SSH pasa a responder en cada dirección de la lista, y solo en ellas. `show running-config` muestra la IPv6 entre corchetes, como la escribe el propio sshd: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* **Sin** `**listen-address**` — o después de `no ssh listen-address` — SSH responde en todas las direcciones del equipo, **IPv4 e IPv6** (`0.0.0.0 [::]`), que es el valor por defecto del propio sshd. Hasta la 0.152.4, cualquier `commit` que tocara `ssh` grababa `ListenAddress 0.0.0.0` y SSH por IPv6 dejaba de responder.
* **Una dirección que el equipo no tiene se rechaza en el** `**commit**`, antes de avisar al sshd: `error: ssh listen-address 192.0.2.99: not an address of this box`. Una dirección de una interfaz que está en una VRF solo se acepta cuando la gestión está en esa VRF (`system` > `management` > `vrf`), que es lo que le permite al sshd escuchar en ella.
* Un `0.0.0.0` (o `::`) junto con una dirección de la misma familia se rechaza: el comodín ya escucha en todas.
* **Una configuración guardada antes de la 0.152.5 carga igual.** Una dirección sola sigue siendo una dirección sola. Un equipo que nunca tuvo un `commit` de `ssh` guardó `ssh listen-address [::]` — la primera dirección del valor por defecto del sshd, leída sola; cargada en un equipo en que el sshd está en el valor por defecto, esa línea sigue valiendo IPv4 e IPv6, en lugar de quitar SSH por IPv4 en el arranque.

**El** `**commit**` **rechaza una configuración en la que nadie más puede entrar por SSH**, o en la que nadie que entra puede cambiar nada — quitarle el rol al último administrador, por ejemplo. La consola no cuenta: puede no estar al alcance de quien está configurando.

# Nombre del equipo (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

El nombre del equipo, en un solo lugar: el de Linux (lo que responde `hostname`, el `/etc/hostname` y la línea `127.0.1.1` de `/etc/hosts`) y el `sysName` que responde SNMP. Antes de la versión 0.145.0, cambiar el nombre era editar esos archivos a mano.

El nombre sigue las reglas de hostname: letras, dígitos y guiones, con puntos separando las partes, hasta 64 caracteres, y **comenzando por letra** — FRR rechaza cualquier otro. `no hostname` vuelve al nombre por defecto de la instalación, `prisma-routing`.

`show running-config` muestra el nombre que tiene el equipo ahora. Una configuración guardada antes de la 0.145.0 no tiene esa línea y no cambia el nombre del equipo al cargar; el primer `save` después del upgrade pasa a grabarla.

A partir de la versión 0.148.0 **el prompt muestra el nombre del equipo**: `cgnat-sp1>` en el modo operacional y `cgnat-sp1# [edit]` en el de configuración. Cambia justo después del `commit` que renombra el equipo, en la misma sesión. Un equipo con el nombre por defecto de la instalación (`prisma-routing`) sigue mostrando `prisma>`, como en las pantallas de esta guía. Un nombre con más de 20 caracteres aparece cortado, con un `~` al final.

Los daemons de FRR reciben el nombre en el `commit`, pero siguen mostrando el nombre con el que se iniciaron.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

Los servidores DNS que consulta el equipo, sin editar `/etc/resolv.conf` a mano. Hasta tres, consultados en el orden en que se escribieron. Un cuarto se rechaza, porque el sistema solo consulta los tres primeros y un cuarto aparecería en la configuración sin usarse nunca. `no dns server <dirección>` elimina uno.

**En un equipo con gestión por DHCP, DHCP deja de tocar el DNS mientras haya** `**dns server**` **configurado.** Sin esto, la próxima renovación del lease volvería a poner los servidores de DHCP, sin aviso. Eliminado el último `dns server`, el equipo vuelve a usar lo que DHCP (o la instalación) había definido.

`show running-config` muestra los `dns server` que se configuraron por la VTY. Los servidores recibidos por DHCP no aparecen ahí, porque no son una configuración suya.

**Un comando por ssh cae en la VTY.** `ssh <cuenta>@<equipo> "show cgnat pool"` lo ejecuta la VTY, con el rol de la cuenta. Solo root y los administradores (`prisma-admin`) reciben un shell del sistema, ya sea por comando directo, por `scp`/`rsync` o cuando la VTY falla. Una cuenta de CGNAT o de solo lectura que intenta un comando del sistema recibe una explicación y la sesión termina.

# Cuentas de usuario

```
configure
 user <nombre>
  role administrator|cgnat-operator
  operator
  ssh-key <tipo> <clave> [comentario]
  password <hash>
  no role
  no operator
  no ssh-key <clave>
  no password
  exit
 no user <nombre>
```

| Comando | Qué hace |
|---------|----------|
| `role administrator\|cgnat-operator` | lo que la cuenta puede cambiar; sin rol, solo lectura |
| `operator` | la cuenta puede actualizar, reiniciar y apagar el equipo y reiniciar el dataplane; `no operator` lo quita |
| `ssh-key <tipo> <clave> [comentario]` | una clave pública autorizada, como aparece en `authorized_keys`; se puede repetir |
| `password <hash>` | un hash crypt; el texto plano se rechaza |
| `no ssh-key <clave>` | quita una clave; basta con su comienzo |
| `no user <nombre>` | elimina la cuenta; `root` no se puede eliminar — restrínjalo con `ssh permit-root-login` |

El hash aparece como `password <set, not shown>` en `show this` y `show configuration`.

`**password**` **recibe un hash crypt, nunca una contraseña en texto plano.** Genérelo con:

```sh
openssl passwd -6
```

## `role` — lo que la cuenta puede cambiar

| Valor | Lo que la cuenta puede cambiar |
|-------|--------------------------------|
| `role administrator` | enrutamiento, CGNAT, cuentas y la propia máquina |
| `role cgnat-operator` | solo la configuración de CGNAT |
| sin `role` | solo lectura                   |

**La configuración es la que decide.** El rol se escribe en el bloque del usuario, sale en `show running-config` y sobrevive al `save` — y el `commit` lo materializa en los grupos del sistema, agregando los que el rol exige y **quitando** los que ya no exige. Una promoción hecha por fuera, directamente en el grupo, se deshace en el commit siguiente: es aquí donde se escribe.

Además del grupo del rol, toda cuenta creada aquí entra en los grupos que dan **alcance** — los sockets del dataplane y los del enrutamiento. Sin ellos la cuenta tiene el cargo y no puede ejercerlo: todo comando falla por permisos, incluidos los de lectura. Por eso, volver a aplicar el rol por la VTY arregla una cuenta cuyas membresías se desacomodaron.

**Actualizar, reiniciar, apagar el equipo y reiniciar el dataplane no vienen de ningún rol.** Desde la 0.149.26 es `operator`, junto al rol: da exactamente `system upgrade <versión>`, `system reboot`, `system shutdown` y `system dataplane restart`, en la VTY y por la API, y nada más de lo que es de root. Vale con cualquier rol, o sin rol: una cuenta del NOC que solo lee la configuración puede ser la que reinicia el equipo. Y un administrador sin `operator` es rechazado en esos cuatro comandos, por nombre. `root` ya puede todo eso y no recibe `operator`.

`no role` devuelve la cuenta a solo lectura. Un rol que no existe se rechaza con la lista de los que existen:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

Y `root` no recibe rol — sus derechos vienen de ser root, no de un grupo:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

El veredicto queda en la primera línea y el motivo en la segunda, dentro del ancho de la consola. Como frase única pasaba de cien columnas y la terminal la partía donde cayera.

El rechazo vale para cualquier rol dado a `root`, incluso el nombre correcto de un rol que existe: no es el rol lo que está mal, es la cuenta.

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
