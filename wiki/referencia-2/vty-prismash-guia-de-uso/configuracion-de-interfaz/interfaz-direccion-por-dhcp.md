# Interfaz: dirección por DHCP

Esta página muestra cómo el equipo pide su propia dirección por DHCP, algo común en un enlace de sucursal. También sirve para montar dos enlaces, uno de ellos de respaldo.


:::info
**En pocas palabras:** `ipv4 address dhcp` hace que el dataplane pida una **concesión** (el "préstamo" de una dirección por un plazo) en esa interfaz. Con ella llegan la dirección, la ruta por defecto y los servidores DNS. `dhcp default-route distance` decide qué enlace gana cuando hay dos.

:::

# Ejemplo: dos enlaces por DHCP

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

* Las dos interfaces piden concesión.
* La `enp3s0` tiene distancia 10, así que su ruta por defecto gana.
* La `enp4s0`, con distancia 20, queda de respaldo.

# Lo que llega con la concesión

| Qué | Adónde va |
|-----|-----------|
| **La dirección** | A la interfaz del dataplane y a su par en Linux. El enrutamiento la ve como una red conectada |
| **La ruta por defecto** | Hacia el router que indicó el servidor, entregada al enrutamiento con la distancia de `dhcp default-route distance` |
| **Los servidores DNS** | Los de la concesión preferida, grabados en `/etc/resolv.conf`, a menos que `dns server` esté configurado: este manda sobre cualquier concesión |

## La distancia de la ruta por defecto

La **distancia** indica qué ruta gana cuando dos llevan al mismo destino: gana la menor.

* Sin `dhcp default-route distance`, la distancia es 254. Cualquier ruta configurada (una estática, el BGP de un túnel) le gana a la concesión.
* Con dos enlaces por DHCP, dé una distancia a cada uno. Gana la menor, y el otro enlace queda de respaldo.
* Cuando la concesión del preferido se acaba, su ruta sale y el tráfico pasa al otro solo.

# Reglas y límites

* La dirección de la concesión no aparece en `show running-config` ni va al archivo guardado. Lo que se configura es `ipv4 address dhcp`.
* Una interfaz tiene la IPv4 por DHCP o escrita, no las dos. El `commit check` lo rechaza.
* Los loopbacks y los túneles no piden concesión.
* Un túnel puede seguir la dirección que dé la concesión: vea `tunnel source <interface>` en [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat).

Medido en laboratorio:

* la concesión llegó 4,4 a 4,6 segundos después del `commit`;
* cuando el servidor cambió la dirección, la interfaz quedó 3,1 segundos sin dirección y volvió con la nueva;
* cuando el servidor desapareció, la concesión expiró al final del plazo y la ruta por defecto pasó al otro enlace.

# Cómo saber si salió bien

`show dhcp client` muestra la concesión de cada interfaz:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

Cómo leerlo:

| Campo | Qué significa |
|-------|---------------|
| `bound`, junto al nombre | La interfaz tiene una concesión válida |
| `address` | La dirección recibida |
| `router` | El router de la ruta por defecto y su distancia. `preferred` marca la ruta que está ganando |
| `server` | El servidor DHCP que dio la concesión |
| `resolvers` | Los servidores DNS de la concesión |
| `lease` | El plazo de la concesión, cuándo se renovó y cuándo expira |
| `followed by` | Los túneles que siguen la dirección de esta interfaz |

También ayudan:

* `show interface <nombre>` muestra la concesión en una línea `dhcp`;
* `show log kind dhcp` registra una concesión obtenida, una dirección cambiada, una concesión perdida y los túneles que siguieron el cambio.

# Próximo paso

* [Interfaz: dirección por PPPoE](/s/wiki-es/doc/interfaz-direccion-por-pppoe-uBXijCEXoS) — cuando el proveedor entrega el enlace en PPPoE
