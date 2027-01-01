# Sistema, SSH, hostname, DNS y cuentas de usuario

Esta página es el mapa de la configuración de la propia máquina: la placa entregada al dataplane, el hardware, el registro de eventos, la gestión, el SSH, el nombre del equipo, el DNS y las cuentas. Forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).


:::info
**En pocas palabras:** casi todo en `system` vale solo a partir del **próximo arranque** o del próximo inicio del dataplane: el `commit` graba la elección y no reinicia nada. Las excepciones son `system` > `logging` y `system` > `management`, que valen en el `commit`.

:::

# El bloque `system`

El **dataplane** es la parte del equipo que reenvía paquetes. Necesita una placa de red solo para él, que usted nombra en `system` > `dataplane`.

## Ejemplo: entregar una placa al dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```


1. `system` > `dataplane` entra en el bloque del dataplane.
2. `interface enp2s0` entrega la placa `enp2s0` (el nombre que le da Linux) al dataplane, en su próximo inicio.
3. `commit` graba la elección. No se reinicia nada ahora.

## Todos los comandos de `system`

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `interface <placa>` | `system` > `dataplane` | entrega esta placa, por el nombre que le da **Linux**, al dataplane en su próximo inicio; un nombre que Linux no tiene se rechaza con la lista de los que tiene |
| `no interface` | `system` > `dataplane` | el equipo deja de tomar una placa en el próximo inicio del dataplane |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | los núcleos del procesador por papel |
| `control-plane`, `buffers` | `system` > `memory` | la memoria por papel |
| `unsupported-sfp allow` | `system` > `hardware` | la placa ixgbe (X520 y familia) acepta un módulo SFP+ que Intel no homologó; `no unsupported-sfp` vuelve al valor por defecto, que lo rechaza |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | el anillo de recepción y el de transmisión de cada cola de la placa, en descriptores (por defecto 1024); el equipo rechaza lo que la placa instalada no acepta; `no rx-ring` y `no tx-ring` vuelven al valor por defecto |
| `host <dirección> [...]` | `system` > `logging` | envía el registro de eventos del equipo a un syslog; vale **en el commit** |
| `vrf <nombre>` | `system` > `management` | los servicios del propio equipo pasan a vivir en la VRF de gestión; vale **en el commit** |

Todos, salvo `logging` y `management`, valen a partir del próximo arranque o del próximo inicio del dataplane: el `commit` graba la elección y **no reinicia nada**. `cpu` y `memory` se explican en [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd), y la elección de la placa en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Hardware: módulo SFP+ no homologado y anillo de la placa](/s/wiki-es/doc/hardware-modulo-sfp-no-homologado-y-anillo-de-la-placa-DZwGoiLueY) | `unsupported-sfp allow`, `rx-ring` y `tx-ring` |
| [Enviar el registro de eventos a un syslog](/s/wiki-es/doc/enviar-el-registro-de-eventos-a-un-syslog-BwpWQnhbOs) | `system` > `logging`: destinos, opciones y cómo verificar |
| [La gestión en una VRF propia](/s/wiki-es/doc/la-gestion-en-una-vrf-propia-f40NstAK2j) | `system` > `management` > `vrf` |
| [SSH: puerto, direcciones y login del root](/s/wiki-es/doc/ssh-puerto-direcciones-y-login-del-root-km2lVn1Chr) | Los ajustes del SSH y las protecciones para no quedarse afuera |
| [Nombre del equipo y DNS](/s/wiki-es/doc/nombre-del-equipo-y-dns-BahQeQiEIx) | `hostname`, `dns server` y qué pasa con un comando por ssh |
| [Cuentas de usuario y roles](/s/wiki-es/doc/cuentas-de-usuario-y-roles-hODOycelZZ) | `user`, `role`, `operator`, claves y contraseñas |

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
