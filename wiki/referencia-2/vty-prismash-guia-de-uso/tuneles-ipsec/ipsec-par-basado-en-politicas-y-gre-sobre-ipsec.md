# IPsec: par basado en políticas y GRE sobre IPsec

Esta página muestra cómo unir el equipo a routers y firewalls de otros fabricantes que no trabajan con túneles basados en rutas: los que protegen solo el tráfico entre dos redes definidas y los que esperan GRE protegido por IPsec.


:::info
**En pocas palabras:** para un par basado en políticas, dígale qué redes proteger con `local-selector` y `remote-selector`, y apunte la ruta a la otra dirección de la subred del túnel. Para GRE sobre IPsec, use un túnel GRE con `tunnel protection ipsec`.

:::

# Con un par basado en políticas

Muchos routers y firewalls se configuran por política: protegen solo el tráfico entre dos redes definidas (por ejemplo `10.20.0.0/24` de su lado y `10.1.0.0/24` de este). Cuando el equipo inicia, propone todo, y un par así lo rechaza (`TS_UNACCEPTABLE`).

**1. Dígale lo que espera su política:**

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

**2. Cree la ruta hacia la red del otro lado.** El siguiente salto es la otra dirección de la subred del túnel, que no necesita existir del otro lado:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

El `commit check` rechaza una ruta que apunta al túnel solo por el nombre: el plano de datos descartaría todo lo que ella lleva.

# GRE sobre IPsec

Para un par que espera GRE protegido por IPsec (modo transporte), use un túnel GRE con `tunnel protection ipsec` y las mismas líneas `tunnel ipsec`:

```
configure
 interface tun2
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel protection ipsec
  tunnel ipsec preshared-key generate
  tunnel ipsec local-id hub-gre
  tunnel ipsec remote-id branch-gre
  ipv4 address 10.255.2.1/30
  exit
 commit
```

* **El GRE protegido nunca sale en claro.** Desde que se crea hasta que el IKE acuerda las SA, y siempre que se quede sin ellas, lo que llevaría se descarta.
* Un túnel IPsec y un GRE sobre IPsec entre los mismos dos equipos necesitan identidades distintas (`local-id`, `remote-id`).

# Próximo paso

[IPsec: sucursal detrás de NAT, con DHCP y renovación](/s/wiki-es/doc/ipsec-sucursal-detras-de-nat-con-dhcp-y-renovacion-WOH3moBMIf)
