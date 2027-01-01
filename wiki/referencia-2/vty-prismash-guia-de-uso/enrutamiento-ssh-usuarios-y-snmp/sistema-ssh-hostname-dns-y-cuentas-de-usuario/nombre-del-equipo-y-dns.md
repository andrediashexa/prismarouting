# Nombre del equipo y DNS

Esta página muestra cómo darle nombre al equipo y elegir los servidores DNS que consulta, sin editar archivos del sistema a mano.


:::info
**En pocas palabras:** `hostname <nombre>` cambia el nombre de Linux, el `sysName` del SNMP y el prompt. `dns server <dirección>` define hasta tres servidores DNS; mientras haya uno, el DHCP deja de tocar el DNS.

:::

# Nombre del equipo (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

El nombre del equipo queda en un solo lugar: el de Linux (lo que responde `hostname`, el `/etc/hostname` y la línea `127.0.1.1` del `/etc/hosts`) y el `sysName` que responde el SNMP. Antes de la versión 0.145.0, cambiar el nombre era editar esos archivos a mano.

| Comando | Qué hace |
|---------|----------|
| `hostname <nombre>` | le da el nombre al equipo |
| `no hostname` | vuelve al nombre por defecto de la instalación, `prisma-routing` |

**Las reglas del nombre:** letras, dígitos y guiones, con puntos separando las partes, hasta 64 caracteres, y **empezando por letra** — el FRR rechaza cualquier otro.

* `show running-config` muestra el nombre que tiene el equipo ahora.
* Una configuración guardada antes de la 0.145.0 no tiene esa línea y no cambia el nombre del equipo al cargar; el primer `save` después de la actualización pasa a grabarla.
* Los daemons del FRR reciben el nombre en el `commit`, pero siguen mostrando el nombre con el que se iniciaron.

## El prompt muestra el nombre

A partir de la versión 0.148.0, **el prompt muestra el nombre del equipo**: `cgnat-sp1>` en el modo operacional y `cgnat-sp1# [edit]` en el de configuración.

* Cambia justo después del `commit` que renombra el equipo, en la misma sesión.
* Un equipo con el nombre por defecto de la instalación (`prisma-routing`) sigue mostrando `prisma>`, como en las pantallas de esta guía.
* Un nombre de más de 20 caracteres aparece cortado, con un `~` al final.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

Los servidores DNS que consulta el equipo, sin editar `/etc/resolv.conf` a mano.

| Comando | Qué hace |
|---------|----------|
| `dns server <dirección>` | agrega un servidor; hasta tres, consultados en el orden en que se escribieron |
| `no dns server <dirección>` | quita uno |

* Un cuarto servidor se rechaza, porque el sistema solo consulta los tres primeros, y un cuarto aparecería en la configuración sin usarse nunca.
* **En un equipo con gestión por DHCP, el DHCP deja de tocar el DNS mientras haya** `**dns server**` **configurado.** Sin eso, la próxima renovación del lease volvería a poner los servidores del DHCP, sin aviso. Quitado el último `dns server`, el equipo vuelve a usar lo que el DHCP (o la instalación) había definido.
* `show running-config` muestra los `dns server` que se configuraron por la VTY. Los servidores recibidos del DHCP no aparecen ahí, porque no son una configuración suya.

# Un comando por ssh cae en la VTY

`ssh <cuenta>@<equipo> "show cgnat pool"` lo ejecuta la VTY, con el rol de la cuenta.

* Solo root y los administradores (`prisma-admin`) reciben un shell del sistema, ya sea por comando directo, por `scp`/`rsync` o cuando falla la VTY.
* Una cuenta de CGNAT o de solo lectura que intenta un comando del sistema recibe una explicación, y la sesión termina.

# Cómo saber si salió bien

Después del `commit`, el prompt muestra el nombre nuevo, y `show running-config` muestra el `hostname` y los `dns server`.

# Próximo paso

* [Cuentas de usuario y roles](/s/wiki-es/doc/cuentas-de-usuario-y-roles-hODOycelZZ)
