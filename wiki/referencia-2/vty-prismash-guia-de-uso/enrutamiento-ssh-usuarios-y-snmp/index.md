# Enrutamiento, SSH, usuarios y SNMP

Esta página es el mapa de todo lo que no es CGNAT en la VTY: rutas estáticas, OSPF, IS-IS, BFD, política de enrutamiento, la placa del dataplane, DNS, SSH, cuentas y SNMP. Cada tema tiene una página corta, con cada comando, el argumento y el efecto.


:::info
**En pocas palabras:** todo lo que enruta va debajo de `router`. Los protocolos son del **FRR**, el conjunto de programas de enrutamiento del equipo. Todos estos cambios exigen la capacidad de **administrador** (`prisma-admin` o root).

:::

# Los bloques de enrutamiento

```
router static
router bgp <AS>
router ospf [vrf <nombre>]
router ospf6
router isis <nombre>
```

* `router static` guarda las rutas que nadie aprende — las estáticas.
* `router bgp`, `router ospf`, `router ospf6` y `router isis` son los protocolos, que corren en el FRR.

Dentro de cada bloque, `?` y TAB ofrecen las declaraciones que modela esta VTY. El resto de la sintaxis del FRR también se acepta, y el propio FRR verifica cada línea en el momento en que se escribe: una línea que él no acepta se rechaza en el prompt, con su respuesta, y no se guarda nada.

# Ejemplo: la primera ruta de un equipo nuevo

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  exit
 commit
```


1. `router static` entra en el bloque de las rutas estáticas.
2. `0.0.0.0/0 next-hop 200.150.0.1` crea la ruta por defecto.
3. `exit` sale del bloque y `commit` aplica.

# Interfaces y enrutamiento

Las declaraciones de interfaz que importan para el enrutamiento están con el resto del bloque en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg):

* `mtu`, que cambia la interfaz del dataplane **y** su TAP juntos (el TAP es la copia del puerto que ven Linux y el FRR);
* `urpf strict|loose|off` — uRPF en una interfaz interna es lo que impide que se traduzca un origen falsificado;
* las líneas de OSPF e IS-IS en el puerto.


:::info
**Toda interfaz con un bloque** `**interface**` **existe para el enrutamiento con su propio nombre.** No hay línea que escribir: el par que ve el enrutamiento se crea solo. `linux-name` solo sirve para darle **otro** nombre. Un puerto que "está configurado y no habla con nadie" es otro tema; el self-test del arranque dice qué puertos quedaron sin par, si quedó alguno.

:::

# Páginas de este tema

## Enrutamiento

| Página | Qué responde |
|--------|--------------|
| [Rutas estáticas: el bloque router static](/s/wiki-es/doc/rutas-estaticas-el-bloque-router-static-K06g0OfsRG) | Rutas estáticas en la tabla principal y en una VRF |
| [OSPF y OSPFv3: los bloques router ospf y router ospf6](/s/wiki-es/doc/ospf-y-ospfv3-los-bloques-router-ospf-y-router-ospf6-OpBGsXBBmi) | Cada comando de los dos bloques, y cómo entra la interfaz en el área |
| [IS-IS y el drenaje para mantenimiento](/s/wiki-es/doc/is-is-y-el-drenaje-para-mantenimiento-MtxExerUWF) | El bloque `router isis` y el bit de sobrecarga |
| [BFD: la caída del vecino en milisegundos](/s/wiki-es/doc/bfd-la-caida-del-vecino-en-milisegundos-MCSeIRLv0b) | Sesiones y perfiles de BFD, y cómo los usan BGP y las estáticas |
| [Ver la tabla de rutas y los daemons](/s/wiki-es/doc/ver-la-tabla-de-rutas-y-los-daemons-essCQ4yAHH) | `show route` × `show ip route`, y qué daemons corren |
| [Tres trampas de enrutamiento](/s/wiki-es/doc/tres-trampas-de-enrutamiento-aB89pbq8bk) | MTU que traba el OSPF, IS-IS fuera de IP, pool con dirección de peering |
| [Listas de AS-path, de comunidad y route-maps](/s/wiki-es/doc/listas-de-as-path-de-comunidad-y-route-maps-qdetwbTrCg) | Las listas y las route-maps |
| [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) | Vecinos, `policy-options` y RPKI |

## Sistema, acceso y gestión

| Página | Qué responde |
|--------|--------------|
| [Sistema, SSH, hostname, DNS y cuentas de usuario](/s/wiki-es/doc/sistema-ssh-hostname-dns-y-cuentas-de-usuario-sABItp0rY8) | El sistema, el SSH, el nombre del equipo, el DNS y las cuentas de usuario |
| [SNMP y API de gestión en el prismash](/s/wiki-es/doc/snmp-y-api-de-gestion-en-prismash-NRJVSns9ES) | El agente SNMP, la API gRPC y los certificados de cliente |

# Ver también

* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — qué puede cambiar cada grupo
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — OSPF e IS-IS en el puerto, MTU, uRPF
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, `policy-options` y RPKI
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — qué responde el agente SNMP
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — qué ofrece la API a quien integra: roles, servicios, límites y health check
* [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC) — los modos y el árbol de comandos
