# Túneles IPsec

Esta página muestra cómo configurar un túnel IPsec (IKEv2) en el equipo, para unirlo a otro equipo, o a un router o firewall de otro fabricante, por un túnel cifrado y correr BGP dentro de él.


:::info
**En pocas palabras:** un túnel IPsec es una interfaz `tun<n>` con `tunnel mode ipsec`. Los dos extremos se autentican con clave precompartida o con certificado. El túnel es **basado en rutas**: es una interfaz, y el enrutamiento decide qué pasa por él.

:::

Direcciones, VRF, MTU, MSS y enrutamiento funcionan como en un túnel GRE, IPIP o WireGuard (vea [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat)). Estas páginas tratan de lo que es distinto.

Algunos términos:

* **IKE** es la conversación en la que los dos extremos se autentican y acuerdan las claves. El equipo habla solo la versión 2 (IKEv2).
* **SA** (asociación de seguridad) es el acuerdo resultante: claves, suite de cifrado y plazo. Hay una SA del IKE y las SA de datos (**ESP**, la parte que cifra los paquetes).
* **Clave precompartida** es una contraseña igual en los dos extremos.

# Un túnel, de principio a fin

En la casa matriz, un túnel hacia una sucursal cuya dirección conoce, con clave precompartida:

```
configure
 interface tun0
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel ipsec preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1400
  exit
 commit
```

`preshared-key generate` crea la clave en el propio equipo y la muestra **una sola vez**, en ese prompt. El otro lado necesita la misma:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

Del otro lado el túnel es el espejo: `tunnel destination 192.0.2.1` y la misma clave en `tunnel ipsec preshared-key`.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [IPsec: las líneas del túnel y las suites](/s/wiki-es/doc/ipsec-las-lineas-del-tunel-y-las-suites-Sai03XPu7V) | Cada línea `tunnel ipsec`, los valores por defecto y las suites que el equipo rechaza |
| [IPsec: certificados](/s/wiki-es/doc/ipsec-certificados-xmHtdooUeI) | Importar certificado y CA, y un túnel que los usa |
| [IPsec: par basado en políticas y GRE sobre IPsec](/s/wiki-es/doc/ipsec-par-basado-en-politicas-y-gre-sobre-ipsec-sXFFh8ELgf) | Cómo hablar con un router o firewall que protege solo dos redes, o espera GRE cifrado |
| [IPsec: sucursal detrás de NAT, con DHCP y renovación](/s/wiki-es/doc/ipsec-sucursal-detras-de-nat-con-dhcp-y-renovacion-WOH3moBMIf) | Sucursal con dirección que cambia, renovación de las claves y par muerto |
| [IPsec: pantallas, monitoreo y rechazos](/s/wiki-es/doc/ipsec-pantallas-monitoreo-y-rechazos-qnQuBSqaNY) | `show tunnel`, `show ipsec`, log, SNMP, API, CGNAT y lo que rechaza el `commit check` |

# Ver también

* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): la interfaz de túnel, las tablas, MTU y MSS
* [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0): el otro túnel cifrado
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): el vecino
