# BGP en una VRF

Esta página muestra cómo darle a una VRF de cliente su propio BGP. Una **VRF** es una tabla de rutas separada dentro del equipo, como un router virtual.


:::info
**En pocas palabras:** `router bgp <AS> vrf <nombre>` acepta los mismos vecinos, familias y políticas del bloque principal. La VRF tiene que existir en Linux, con `vrf <nombre> table <n>`.

:::

# Un ejemplo comentado

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```


1. `vrf red table 10`: crea el dispositivo de la VRF `red` en Linux, en la tabla 10.
2. `interface enp2s0` > `vrf 10`: coloca la interfaz en la misma tabla (el `vrf <n>` de las interfaces tiene que ser el mismo número del `table`) (vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)).
3. `router bgp 65000 vrf red`: el BGP de la VRF, con un vecino y la familia IPv4.

# Reglas

* **El AS local es el del bloque.** El mismo AS vecino puede ser eBGP en un bloque e iBGP en otro, y el aviso de `maximum-prefix` sigue eso (vea [BGP: aviso de sesión eBGP sin maximum-prefix](/s/wiki-es/doc/bgp-aviso-de-sesion-ebgp-sin-maximum-prefix-acsorowMqV)).
* **Las rutas entre VRFs** pasan con `vrf-import`, por una política. Vea [policy-options: rutas entre VRFs (vrf-import)](/s/wiki-es/doc/policy-options-rutas-entre-vrf-vrf-import-hmLfUXNcuK).
* **Los nombres que empiezan por** `**prisma-**` son de las VRFs del propio equipo: `vrf <nombre> table` los rechaza, y ninguna ruta entra en ellas ni sale de ellas por `vrf-import`.
* Una misma dirección de vecino en el bloque principal y en el bloque de la VRF son dos vecinos diferentes.

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — la visión general
* [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — el `vrf-import` y las políticas
