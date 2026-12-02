# Túneles WireGuard

Cómo se configura un túnel WireGuard en el equipo, cómo se hacen y se guardan sus claves, y qué muestran sobre él las pantallas, el SNMP y la API de gestión. Para quien va a unir dos equipos - o el equipo y un servidor Linux, un router de otro fabricante o una sucursal detrás de NAT - por un túnel cifrado y correr BGP dentro de él.


:::info
Un túnel WireGuard es la misma interfaz `tun<n>` de un túnel GRE o IPIP, con `tunnel mode wireguard`. Direcciones, VRF, MTU, MSS y enrutamiento funcionan como en la página *Túneles GRE e IPIP*; esta página trata de lo que es distinto.

:::

## Un túnel, de principio a fin

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

`private-key generate` crea la clave de este extremo en el propio equipo y muestra la clave **pública** - la que se entrega al otro lado:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

Del otro lado el túnel es el espejo: su propia clave, la clave pública de este equipo en `peer-public-key` y `tunnel destination 192.0.2.1`.

## Las líneas del túnel

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel mode wireguard` | un túnel WireGuard | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | la dirección de este extremo, adonde envía el par. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguna; obligatoria |
| `tunnel destination <dirección>` | la dirección del par | ninguna: el equipo la aprende en el primer handshake del par |
| `tunnel wireguard listen-port <1-65535>` | el puerto UDP en que escucha este extremo | `51820`; un túnel por puerto |
| `tunnel wireguard private-key <clave>` o `generate` | la clave de este extremo | ninguna; obligatoria |
| `tunnel wireguard peer-public-key <clave>` | la clave pública del par | ninguna; obligatoria |
| `tunnel wireguard peer-port <1-65535>` | el puerto del par, cuando hay destino | `51820`     |
| `tunnel wireguard allowed-prefix <prefijo>` | un prefijo desde donde el par puede enviar; puede repetirse | cualquier dirección |
| `tunnel wireguard keepalive <1-65535>` | segundos entre keepalives | apagado     |
| `tunnel wireguard preshared-key <clave>` o `generate` | una segunda clave opcional, igual en los dos extremos | ninguna     |
| `no tunnel wireguard ...` | quita la línea |             |

**Un par por túnel.** Cada túnel es un enlace punto a punto con contadores propios; un hub con varias sucursales tiene un túnel por sucursal, cada uno en su puerto.

**Cambiar cualquiera de estas líneas reconstruye el túnel** en el mismo `commit`: el par vuelve a hacer el handshake y los contadores del túnel empiezan de cero.

## Las claves


:::warning
**La clave privada y la clave precompartida nunca aparecen.** Toda pantalla - `show running-config`, `show configuration`, `show this`, `show configuration compare` - escribe `<set, not shown>` en su lugar, y la API de gestión nunca las devuelve: dice solo si cada una está definida y entrega la clave pública. Una clave cambiada en el candidato aparece en `show configuration compare` como una línea `-` y una `+`, las dos enmascaradas.

:::

* `**private-key generate**` se escribe en el prompt y muestra solo la clave pública. El archivo de configuración guarda la clave en sí, para que el equipo la cargue en el arranque; el archivo solo lo leen los administradores del equipo.
* `**preshared-key generate**` muestra la clave **una vez**, en ese prompt: el otro lado necesita la misma clave, y ninguna pantalla la vuelve a mostrar.
* La clave también puede escribirse entera - 44 caracteres en base64, el formato de `wg genkey` y de otros fabricantes.
* `show tunnel` da la clave pública de este extremo en cualquier momento.

## Detrás de NAT

El lado detrás del NAT es el que tiene `tunnel destination` y `keepalive`; el lado con dirección pública puede dejar fuera `tunnel destination` y aprende la dirección y el puerto del NAT en el primer handshake.


:::tip
**Detrás de NAT, el keepalive es lo que mantiene el túnel alcanzable.** Un NAT olvida un flujo parado después de su tiempo límite de UDP, y desde entonces el lado de afuera ya no alcanza al de adentro. Medido en laboratorio, con un NAT de 20 segundos de tiempo límite y el túnel parado durante 45 segundos: con `keepalive 10` en el lado detrás del NAT, pasaron 5 de 5 pings; sin keepalive, 0 de 5. Use un keepalive menor que el tiempo límite del NAT - 25 segundos es el valor usual.

:::

## Enrutamiento dentro de él

El BGP corre sobre un túnel WireGuard como sobre cualquier interfaz:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

* **Las direcciones del túnel son** `**/30**` **o** `**/31**` (`/126` o `/127` en IPv6): el equipo alcanza al par por la otra dirección de esa subred, y el `commit check` rechaza cualquier otro tamaño.
* **Los hellos comunes de OSPF no cruzan WireGuard**: van a una dirección multicast, que el túnel no lleva. OSPF funciona con `ip ospf network non-broadcast` en el túnel y un `neighbor` en `router ospf`; el `commit check` avisa cuando eso falta. BGP no necesita nada.
* `**tunnel underlay vrf**` **se rechaza**: el túnel WireGuard envía y recibe en la tabla principal, así que su WAN tiene que estar en la tabla principal.

Medido en laboratorio: eBGP entre dos equipos y entre un equipo y un servidor Linux detrás de NAT, las rutas en la tabla de reenvío y tráfico entre las redes de cada lado - y de nuevo, igual, después de `save`, los dos equipos reiniciados y la configuración guardada cargada, con las mismas claves públicas.

## Origen por DHCP

Con `tunnel source <interface>` el origen es la dirección que tenga esa interfaz, y el túnel sigue una concesión DHCP que cambia de dirección: el equipo rehace el túnel a partir de la dirección nueva, y el otro extremo aprende la dirección en el handshake siguiente, sin que nadie lo toque. Medido en laboratorio: el tráfico volvió 5 segundos después del cambio de dirección. Es el modo indicado para el enlace de una sucursal cuya dirección cambia.

## MTU

WireGuard suma 60 bytes a cada paquete sobre IPv4 (80 sobre IPv6). `mtu 1420` en una WAN de 1500 bytes hace que los paquetes llenos quepan sin fragmentar.

## Qué muestran las pantallas

```
prisma> show tunnel
  tun1  wireguard
    source        192.0.2.1
    destination   -
    underlay vrf  0 (default)
    listen-port   51821
    public key    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
    private key   set, not shown
    peer          3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
    peer port     learned from its handshake
    allowed       any (0.0.0.0/0, ::/0)
    keepalive     off
    preshared key none
    peer now      192.0.2.3:51149
    peer state    established
    handshake     4 s ago
    received      0 s ago
    bytes         in 1968, out 2814 (23 and 19 packets)
    state         up
    addresses     10.255.1.1/30
    mtu           1420, 1480 on the underlay (60 bytes of wireguard)
    linux         tun4097 tun1
    tcp-mss       not clamped
    encryption    WireGuard: ChaCha20-Poly1305, keys agreed by Curve25519
```

| Línea | Qué dice |
|-------|----------|
| `peer now` | la dirección y el puerto adonde envía el equipo ahora - aquí, el NAT delante del par |
| `peer state` | `established` (claves acordadas y vigentes), `handshaking` (todavía no) o `dead` (sin ruta hasta el par) |
| `handshake` | segundos desde el último handshake completo; WireGuard renueva las claves cada 2 minutos mientras algo pasa, así que más de 3 minutos es un par que dejó de responder |
| `received` | segundos desde el último paquete del par, keepalives incluidos |
| `bytes` | lo que el túnel recibió y envió |

* **SNMP**: la `prWgPeerTable` de PRISMA-ROUTING-MIB tiene una fila por túnel WireGuard - el túnel, el estado del par, su dirección actual, la edad del handshake, el último paquete recibido y los bytes. El template de Zabbix la descubre y abre un problema para un par que no está establecido y para un handshake de más de 3 minutos. El túnel también es una fila de IF-MIB, `ifType` `tunnel(131)`.
* **API de gestión**: `ListTunnels` da lo mismo que `show tunnel`; el túnel en la configuración dice `private_key_set` y `preshared_key_set` y entrega `public_key`, nunca las claves.

## Qué rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `no tunnel wireguard private-key` (o `peer-public-key`, `source`) | el túnel se crea con los tres |
| `tunnel underlay vrf on a WireGuard tunnel` | el túnel WireGuard solo funciona en la tabla principal |
| `10.255.2.1/24 has no far end` | las direcciones del túnel son `/30` o `/31` (`/126`, `/127`) |
| `a tunnel already made` | dos túneles WireGuard en el mismo puerto, o con la misma clave de par |
| `tunnel wireguard keepalive on a gre tunnel` | las líneas `tunnel wireguard` son solo para `tunnel mode wireguard` |

# Vea también

* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — la interfaz de túnel, las tablas, MTU y MSS
* [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc) — el túnel IKEv2, para pares de otros fabricantes
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — el vecino
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — direcciones, VRF, MTU y el resto del bloque
