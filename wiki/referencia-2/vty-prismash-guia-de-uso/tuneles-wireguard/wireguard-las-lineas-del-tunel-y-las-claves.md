# WireGuard: las líneas del túnel y las claves

Esta página lista cada línea que acepta un túnel WireGuard, con su valor por defecto, y explica cómo se crean, se muestran y se guardan las claves.


:::info
**En pocas palabras:** son obligatorios `tunnel mode wireguard`, `tunnel source`, la clave privada y la clave pública del par. Un par por túnel. Cambiar cualquier línea reconstruye el túnel.

:::

# Ejemplo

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

# Las líneas del túnel

**Extremos**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel mode wireguard` | un túnel WireGuard | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | la dirección de este extremo, adonde envía el par. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguna; obligatoria |
| `tunnel destination <dirección>` | la dirección del par | ninguna: el equipo la aprende en el primer handshake del par |
| `tunnel wireguard listen-port <1-65535>` | el puerto UDP en el que escucha este extremo | `51820`; un túnel por puerto |
| `tunnel wireguard peer-port <1-65535>` | el puerto del par, cuando hay destino | `51820`     |

**Claves**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel wireguard private-key <clave>` o `generate` | la clave de este extremo | ninguna; obligatoria |
| `tunnel wireguard peer-public-key <clave>` | la clave pública del par | ninguna; obligatoria |
| `tunnel wireguard preshared-key <clave>` o `generate` | una segunda clave opcional, igual en los dos extremos | ninguna     |

**Tráfico y mantenimiento**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel wireguard allowed-prefix <prefijo>` | un prefijo desde el que el par puede enviar; puede repetirse | cualquier dirección |
| `tunnel wireguard keepalive <1-65535>` | segundos entre keepalives (paquetes pequeños que mantienen el camino abierto) | desactivado |
| `no tunnel wireguard ...` | quita la línea |             |

**Un par por túnel.** Cada túnel es un enlace punto a punto con sus propios contadores. Un hub con varias sucursales tiene un túnel por sucursal, cada uno en su puerto.


:::warning
**Cambiar cualquiera de estas líneas reconstruye el túnel** en el mismo `commit`: el par hace el handshake de nuevo y los contadores del túnel vuelven a empezar desde cero.

:::

# Las claves

| Cómo | Qué pasa |
|------|----------|
| `private-key generate` | escrito en el prompt, muestra solo la clave pública. El archivo de configuración guarda la clave en sí, para que el equipo la cargue en el arranque; el archivo solo lo pueden leer los administradores del equipo |
| `preshared-key generate` | muestra la clave **una sola vez**, en ese prompt: el otro lado necesita la misma clave, y ninguna pantalla la vuelve a mostrar |
| clave escrita completa | 44 caracteres en base64, el formato de `wg genkey` y de otros fabricantes |
| `show tunnel` | da la clave pública de este extremo en cualquier momento |


:::warning
**La clave privada y la clave precompartida nunca aparecen.** Toda pantalla (`show running-config`, `show configuration`, `show this`, `show configuration compare`) escribe `<set, not shown>` en su lugar, y la API de gestión nunca las devuelve: solo dice si cada una está definida y entrega la clave pública. Una clave cambiada en la candidata aparece en `show configuration compare` como una línea `-` y una `+`, las dos enmascaradas.

:::

# Próximo paso

[WireGuard: NAT, DHCP, enrutamiento y MTU](/s/wiki-es/doc/wireguard-nat-dhcp-enrutamiento-y-mtu-uNFzwcgvIh)
