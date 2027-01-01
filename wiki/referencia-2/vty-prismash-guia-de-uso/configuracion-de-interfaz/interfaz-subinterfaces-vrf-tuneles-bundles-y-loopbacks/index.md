# Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks

Esta página reúne las interfaces que no son solo un puerto físico: subinterfaces con VLAN, interfaces en VRF, túneles, bundles LACP y loopbacks. Forma parte de [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).


:::info
**En pocas palabras:** los loopbacks, bundles, túneles y subinterfaces **nacen cuando usted los nombra** (`interface loop0`, `interface ae0`, `interface tun0`, `interface enp3s0.100`) y desaparecen con `no interface <nombre>`. La VRF es una línea (`vrf <n>`) dentro de cualquier interfaz.

:::

# Un ejemplo que junta los temas

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* `interface loop0` crea el loopback solo por nombrarlo.
* `ipv4 address 10.99.0.1/32` le da una dirección que nunca cae junto con un puerto.
* `commit` aplica. El loopback entra en Linux y en el enrutamiento como `loop0`, sin ninguna línea extra.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [Interfaz: loopbacks, bundles LACP y túneles](/s/wiki-es/doc/interfaz-loopbacks-bundles-lacp-y-tuneles-b0pKZUkkaQ) | Cómo crear una interfaz que siempre está levantada, juntar puertos en un bundle y crear un túnel |
| [Interfaz: subinterfaces y VLAN](/s/wiki-es/doc/interfaz-subinterfaces-y-vlan-7XYYXq1DsU) | Cómo crear una subinterfaz con tag, de principio a fin, y qué se rechaza |
| [Interfaz: VRF](/s/wiki-es/doc/interfaz-vrf-PeJiddCJNQ) | Cómo poner una interfaz en una tabla de enrutamiento separada y crear la VRF de Linux |
| [Interfaz: la gestión en una VRF propia](/s/wiki-es/doc/interfaz-la-gestion-en-una-vrf-propia-a07KNHwxgw) | Cómo aislar la gestión en una VRF y por dónde sale cada servicio del equipo |

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la página que reúne este tema
