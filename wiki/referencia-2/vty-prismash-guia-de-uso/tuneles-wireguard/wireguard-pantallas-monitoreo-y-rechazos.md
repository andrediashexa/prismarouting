# WireGuard: pantallas, monitoreo y rechazos

Esta página muestra lo que dicen `show tunnel`, el SNMP y la API sobre un túnel WireGuard, y lo que rechaza el `commit check`.


:::info
**En pocas palabras:** en `show tunnel`, mire `peer state` (debe ser `established`) y `handshake` (más de 3 minutos es un par que dejó de responder).

:::

# La pantalla del túnel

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
| `peer now` | la dirección y el puerto adonde el equipo envía ahora; aquí, el NAT delante del par |
| `peer state` | `established` (claves acordadas y válidas), `handshaking` (todavía no) o `dead` (sin ruta hasta el par) |
| `handshake` | segundos desde el último handshake completo; WireGuard renueva las claves cada 2 minutos mientras pasa algo, así que más de 3 minutos es un par que dejó de responder |
| `received` | segundos desde el último paquete del par, keepalives incluidos |
| `bytes` | lo que el túnel recibió y envió |

# Dónde más seguirlo

| Dónde | Qué muestra |
|-------|-------------|
| SNMP  | la `prWgPeerTable` de la PRISMA-ROUTING-MIB tiene una fila por túnel WireGuard: el túnel, el estado del par, su dirección actual, la edad del handshake, el último paquete recibido y los bytes. La plantilla de Zabbix la descubre y abre un problema para un par que no está establecido y para un handshake de más de 3 minutos. El túnel también es una fila de la IF-MIB, `ifType` `tunnel(131)` |
| API de gestión | `ListTunnels` da lo mismo que `show tunnel`; el túnel en la configuración dice `private_key_set` y `preshared_key_set` y entrega `public_key`, nunca las claves |

# Lo que rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `no tunnel wireguard private-key` (o `peer-public-key`, `source`) | el túnel se crea con los tres |
| `tunnel underlay vrf on a WireGuard tunnel` | el túnel WireGuard solo funciona en la tabla principal |
| `10.255.2.1/24 has no far end` | las direcciones del túnel son `/30` o `/31` (`/126`, `/127`) |
| `a tunnel already made` | dos túneles WireGuard en el mismo puerto, o con la misma clave de par |
| `tunnel wireguard keepalive on a gre tunnel` | las líneas `tunnel wireguard` son solo para `tunnel mode wireguard` |

# Cómo saber si salió bien

En `show tunnel`: `peer state established`, `handshake` de menos de 3 minutos y `bytes` subiendo mientras pasa el tráfico.

# Ver también

* [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0): la visión general
