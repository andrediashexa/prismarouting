# Gestión en VRF: escribir la configuración

Esta página escribe la configuración de la gestión en VRF y la verifica con `commit check`, antes de aplicarla.

# El ejemplo

| Qué | Valor en el ejemplo |
|-----|---------------------|
| Placa de gestión | `enp1s0`            |
| Direcciones de gestión | `192.0.2.10/24` y `2001:db8:6::10/64` |
| Gateway de gestión | `192.0.2.1` y `2001:db8:6::1` |
| Red del NOC | `198.51.100.0/24`   |
| Upstream de los suscriptores | `203.0.113.254`     |

# 1. Escriba la configuración

```
configure
 vrf mgmt table 100
 interface enp1s0
  vrf 100
  exit
 vrf mgmt
  ip route 0.0.0.0/0 192.0.2.1
  ip route 198.51.100.0/24 192.0.2.1
  ipv6 route ::/0 2001:db8:6::1
  exit
 router static
  0.0.0.0/0 next-hop 203.0.113.254
  exit
 system
  management
   vrf mgmt
   exit
  exit
```

| Línea | Qué cambia |
|-------|------------|
| `vrf mgmt table 100` | crea la VRF `mgmt` en el Linux, en la tabla 100 |
| `interface enp1s0` / `vrf 100` | la placa de gestión entra en la tabla 100, con sus direcciones, IPv4 e IPv6 |
| `vrf mgmt` / `ip route`, `ipv6 route` | las rutas de la gestión, dentro de la VRF: las dos defaults y cualquier otra red desde la que usted administra el equipo |
| `router static` / `0.0.0.0/0 next-hop` | la default de los suscriptores, en la tabla principal, que ahora ya no tiene con quién competir |
| `system` > `management` > `vrf mgmt` | le dice al equipo que sus servicios viven en la VRF. Sin esto, la placa va a la VRF y el equipo **no** responde por ella |

Cuidados:

* El `router static` es solo la tabla principal. La ruta estática de una VRF va en su bloque `vrf <nombre>`, cerrado con `exit` o `exit-vrf`.
* El próximo salto de cada ruta de la VRF tiene que estar en una red que la placa de gestión alcance.
* El bloque `vrf` de una interfaz y las VRF del Linux están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).


:::info
**Para que el SSH responda solo en la gestión**, liste sus dos direcciones en `ssh listen-address`, como en `snmp` y en `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. Con la gestión en la VRF, el `commit` acepta esas direcciones.

:::

# 2. Verifique antes de aplicar

```
commit check
```

| El rechazo empieza con | Qué falta |
|------------------------|-----------|
| `management vrf mgmt: no such VRF here` | la línea `vrf mgmt table 100` |
| `management vrf mgmt: no interface is in it` | el `vrf 100` en la placa de gestión. Sin nadie adentro, el tráfico del propio equipo iría a una tabla sin salida |
| `interface enp1s0: Linux's, so 'vrf' alone applies` | la placa es solo del Linux, y su bloque tiene algo además de `vrf` |
| `interface enp1s0: vrf 100 has no VRF device` | la placa es solo del Linux, y ningún `vrf <nombre> table 100` crea su tabla |
| `this next hop is on no connected network:` | una ruta de la VRF apunta a un gateway que la placa de gestión no alcanza |

El `commit check` también rechaza un `vrf` en una interfaz que no tienen ni el dataplane ni el Linux. Normalmente es un nombre mal escrito.

# Próximo paso

[Gestión en VRF: aplicar y verificar](/s/wiki-es/doc/gestion-en-vrf-aplicar-y-verificar-cbattxX7mS)
