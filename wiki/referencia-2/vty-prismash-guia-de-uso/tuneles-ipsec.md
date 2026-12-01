# Túneles IPsec

Cómo se configura un túnel IPsec (IKEv2) en el equipo, con clave precompartida o certificados, cómo encuentra una sucursal detrás de NAT o con dirección dinámica, y qué muestran sobre él las pantallas, el registro de eventos, el SNMP y la API de gestión. Para quien va a unir el equipo a otro equipo, o a un router o firewall de otro fabricante, por un túnel cifrado y correr BGP dentro de él.


:::info
Un túnel IPsec es la misma interfaz `tun<n>` de un túnel GRE, IPIP o WireGuard, con `tunnel mode ipsec`. Direcciones, VRF, MTU, MSS y enrutamiento funcionan como en la página *Túneles GRE e IPIP*; esta página trata de lo que es distinto. El túnel es **basado en rutas**: es una interfaz, y el enrutamiento decide qué pasa por él.

:::

## Un túnel, de principio a fin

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

`preshared-key generate` crea la clave en el propio equipo y la muestra **una vez**, en ese prompt - el otro lado necesita la misma:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

Del otro lado el túnel es el espejo: `tunnel destination 192.0.2.1` y la misma clave en `tunnel ipsec preshared-key`.

## Las líneas del túnel

| Comando | Qué hace | Valor por defecto |
|---------|----------|-------------------|
| `tunnel mode ipsec` | un túnel IPsec | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | la dirección de este extremo, donde escucha el IKE. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguna; obligatoria |
| `tunnel destination <dirección>` | la dirección del otro lado; con ella, este extremo inicia y mantiene el túnel | ninguna: **acepta al par que se autentique**, venga de donde venga |
| `tunnel ipsec preshared-key <clave>` o `generate` | la clave igual en los dos extremos, de 16 a 128 caracteres | ninguna; esta o un certificado |
| `tunnel ipsec certificate <nombre>` | el certificado de este extremo (y su clave privada), por nombre en el almacén del equipo | ninguno           |
| `tunnel ipsec ca <nombre>` | la CA contra la que se verifica el certificado del par | ninguna; obligatoria con certificado |
| `tunnel ipsec local-id <id>` | la identidad que presenta este extremo | la dirección de `tunnel source` |
| `tunnel ipsec remote-id <id>` | la identidad que el par debe presentar | cualquiera        |
| `tunnel ipsec ike-proposal <propuesta>` | una suite del IKE; puede repetirse, en orden de preferencia | AES-256-GCM primero |
| `tunnel ipsec esp-proposal <propuesta>` | una suite del ESP; puede repetirse; un grupo DH en ella activa el PFS | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | segundos entre renovaciones de la SA del IKE | 14400             |
| `tunnel ipsec sa-lifetime <20-86400>` | segundos entre renovaciones de las SA de datos | 3600              |
| `tunnel ipsec dpd <0-3600>` | segundos entre verificaciones de par muerto; `0` lo desactiva | 10                |
| `tunnel ipsec local-selector <prefijo>`, `remote-selector <prefijo>` | los selectores de tráfico, para un par basado en políticas; pueden repetirse | todo              |
| `tunnel protection ipsec` | en un túnel `tunnel mode gre`: protege el GRE con IPsec | ninguno           |
| `no tunnel ipsec ...` | quita la línea |                   |

Las propuestas usan la sintaxis de strongSwan, la misma de muchos fabricantes: `aes256gcm16-prfsha384-ecp384` es AES-256-GCM, PRF SHA-384 y el grupo DH 20. Las que el equipo ofrece por defecto, en este orden, son `aes256gcm16-prfsha384-ecp384`, `aes256gcm16-prfsha256-ecp256`, `aes256gcm16-prfsha256-modp2048` y `aes256-sha256-modp2048`: AES-256-GCM primero, la más barata por paquete, y AES-256-CBC con SHA-256 al final, para un par sin GCM.

**Cambiar una línea** `**tunnel ipsec**` **no baja la interfaz**: direcciones, rutas y BGP se mantienen; la SA del IKE de ese túnel se termina y se negocia de nuevo con la configuración nueva, en pocos segundos.

## Las suites que el equipo rechaza

Solo AES-GCM, o AES-CBC con SHA-2, con grupos DH 14, 19, 20 o mayores. Una propuesta débil se acepta en el prompt y **la rechaza el** `**commit check**`**, diciendo por qué**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

Lo mismo vale para DES, MD5, SHA-1, los grupos DH 1, 2, 5 y 22 a 24, el cifrado nulo y ChaCha20-Poly1305, cada uno con su motivo; para una propuesta AES-CBC sin SHA-2, una propuesta de IKE sin grupo DH; y para `tunnel ipsec ike-version 1`: el IKEv1 es obsoleto, y el equipo habla solo IKEv2.

## Con un par basado en políticas

Muchos routers y firewalls se configuran por política: protegen solo el tráfico entre dos redes definidas (por ejemplo `10.20.0.0/24` de su lado y `10.1.0.0/24` de este). Cuando el equipo inicia propone todo, y un par así lo rechaza (`TS_UNACCEPTABLE`). Dígale lo que su política espera:

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

Y la ruta hacia la red del otro lado usa como siguiente salto la otra dirección de la subred del túnel - que no necesita existir del otro lado:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

El `commit check` rechaza una ruta que apunta al túnel solo por su nombre: el plano de datos descartaría todo lo que lleva.

## Certificados

Un certificado y su clave privada **no quedan en la configuración**: quedan en un almacén del equipo, y el túnel los nombra. Así la configuración - y todo respaldo de ella - nunca lleva una clave privada. El certificado (con su clave) y la CA se pegan en el prompt, en PEM, terminados por una línea vacía:

```
prisma> ipsec pki import ca lab-ca
prisma> ipsec pki import certificate hub
```

```
prisma> show ipsec pki
  hub  certificate, private key held, not shown
    subject   CN=hub.example
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    1A:12:E7:A2:68:58:FE:16:63:C7:F7:D0:0B:0E:21:E4
              :90:D9:F5:EB:FD:BD:96:1F:EB:79:DD:1E:1F:6E:28:95
  lab-ca  ca
    subject   CN=Lab CA
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    DA:68:C2:50:42:0C:1C:88:63:F0:05:3E:A7:31:23:83
              :C5:44:3C:CB:2B:25:1A:F9:09:54:6F:93:58:9C:80:F7
```

* La clave privada nunca aparece en ninguna pantalla; `show ipsec pki` solo dice que está guardada.
* La importación rechaza una clave que no es la del certificado y una clave cifrada (con contraseña).
* `ipsec pki delete <nombre>` quita un certificado que ningún túnel usa.
* Restaurar la configuración en otro equipo exige importar los certificados de nuevo; hasta entonces el `commit check` rechaza el túnel que los nombra.
* Importar y quitar son solo para administradores, en el prompt y por la API.

Un túnel con certificados:

```
configure
 interface tun1
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel ipsec certificate hub
  tunnel ipsec ca lab-ca
  tunnel ipsec local-id hub.example
  tunnel ipsec remote-id branch1.example
  ipv4 address 10.255.1.1/30
  mtu 1400
  exit
 commit
```

## Sucursal detrás de NAT o con dirección dinámica

**La casa matriz deja fuera** `**tunnel destination**`**.** El túnel acepta al par que se autentique, venga de donde venga, y lo sigue cuando su NAT cambia de puerto o su línea cambia de dirección. Con varios túneles así en la misma `tunnel source`, cada uno necesita su `tunnel ipsec remote-id`: es por la identidad que el equipo elige el túnel.

**La sucursal es la que tiene** `**tunnel destination**`: ella inicia, y su NAT se mantiene abierto por los keepalives que el equipo envía cada 10 segundos.


:::tip
Medido en laboratorio, con la sucursal detrás de un NAT que cambió primero de puerto y después de dirección: la casa matriz siguió a la sucursal las dos veces sin que nadie interviniera: 12 segundos después del cambio de puerto y 45 segundos después del cambio de dirección - el tiempo hasta los siguientes mensajes del IKE de la sucursal.

:::

## La sucursal con dirección por DHCP

En la sucursal, `tunnel source <interface>` hace que el origen sea la dirección que tenga esa interfaz. Cuando la concesión cambia la dirección, el equipo reescribe la configuración del IKE con la dirección nueva, termina la SA del IKE y negocia de nuevo a partir de ella; la matriz, sin `tunnel destination`, acepta a la sucursal desde donde venga. Medido en laboratorio: el tráfico volvió 9,5 a 11 segundos después del cambio de dirección. Sin `tunnel ipsec local-id`, la identidad de la sucursal es su dirección y cambia con ella: en la matriz, deje `remote-id` afuera o dé a la sucursal un `local-id` fijo.

## Renovación, par muerto y reinicio

* Las SA se renuevan solas (`ike-lifetime`, `sa-lifetime`). Medido con renovaciones cada 30 segundos, en los dos sentidos: como máximo 3 de 600 pings perdidos.
* Con `dpd 10`, un par que dejó de responder se da por muerto en unos 20 a 35 segundos. Con `tunnel destination`, el equipo reintenta sin parar hasta que el par vuelve; medido, el túnel volvió 4 segundos después del camino.
* Un par que se reinicia y negocia de nuevo se acepta en el acto: la SA vieja se descarta.

## GRE sobre IPsec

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

* **El GRE protegido nunca sale en claro**: desde que se crea hasta que el IKE acuerda las SA - y siempre que se quede sin ellas - lo que llevaría se descarta.
* Un túnel IPsec y un GRE sobre IPsec entre los mismos dos equipos necesitan identidades distintas (`local-id`, `remote-id`).

## Qué muestran las pantallas

```
prisma> show tunnel tun1
  tun1  ipsec
    source        192.0.2.1
    destination   -: any peer that authenticates
    underlay vrf  0 (default)
    ike           IKEv2, certificate hub, CA lab-ca
    local id      hub.example
    remote id     s.example
    ike proposals aes256gcm16-prfsha384-ecp384 and 3 more
    esp proposals aes256gcm16, aes256-sha256
    lifetimes     IKE 14400 s, CHILD 3600 s, dpd 10 s
    ike sa        ESTABLISHED, 5 s old, rekey in 3 h 55 min
    peer now      192.0.2.3:23391 (behind NAT)
    ike suite     AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384
    child sa      in ca6db95d out cadec115, INSTALLED, 5 s old
                  AES_GCM_16-256, rekey in 55 min
    bytes         in 2228, out 2076 (18 and 20 packets)
    last failure  none recorded
    state         up
    addresses     10.255.1.1/30
    mtu           1400, 1465 on the underlay (65 bytes of ipsec)
    linux         tun4098 tun1
    tcp-mss       not clamped
    encryption    IPsec ESP, AES_GCM_16-256
```

| Línea | Qué dice |
|-------|----------|
| `ike sa` | el estado de la SA del IKE, su edad y el tiempo hasta su renovación |
| `peer now` | la dirección y el puerto del par como el IKE lo ve - aquí, el NAT delante de él |
| `child sa` | las SA de datos: sus SPI, estado, edad y suite |
| `bytes` | lo que el plano de datos cifró y descifró en esas SA; una renovación empieza SA nuevas desde cero |
| `last failure` | la última negociación que falló en este túnel, en palabras del equipo |

Entre dos equipos Prisma que tienen `tunnel destination` los dos inician a la vez, y la pantalla muestra dos SA del IKE: las dos valen, y es normal.

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

* **La clave precompartida nunca aparece**: toda pantalla - `show running-config`, `show configuration`, `show this`, `show configuration compare` - escribe `<set, not shown>`, y la API nunca la devuelve.
* **Registro de eventos**: `show log kind ipsec` trae cada SA del IKE establecida (con la dirección del par, que es como la casa matriz sabe de dónde vino la sucursal), cada SA perdida con su motivo, y cada negociación que falló.
* **SNMP**: la `prIpsecTunnelTable` de la PRISMA-ROUTING-MIB tiene una fila por túnel IPsec - el estado de la SA del IKE, el par, su edad, las SA de datos, sus bytes y paquetes y la última falla. La plantilla de Zabbix la descubre y abre un problema para un túnel sin SA del IKE.
* **API de gestión**: `ListTunnels` da lo mismo que `show tunnel`; el túnel en la configuración dice `ike_preshared_key_set`, nunca la clave; `ListIpsecPki`, `ImportIpsecPki` y `DeleteIpsecPki` son el almacén de certificados.

## En un equipo que también hace CGNAT

El tráfico de un suscriptor que entra en el túnel se traduce, como en cualquier túnel, a menos que el pool tenga `bypass destination` para la red del otro lado. `show tunnel` lo avisa en un equipo con pool.

## Qué rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `no tunnel ipsec preshared-key or certificate` | el túnel se autentica por clave o por certificado |
| `both a preshared key and a certificate` | una forma de autenticarse por túnel |
| `a certificate and no tunnel ipsec ca` | el certificado del par se verifica contra una CA |
| `a certificate this box does not hold` | impórtelo antes con `ipsec pki import` |
| `IKEv1 is refused` | el IKEv1 es obsoleto |
| `3des is refused in an ike-proposal` (y semejantes) | suites débiles, con el motivo |
| `tunnel underlay vrf on an IPsec tunnel` | el IKE corre en la tabla principal; la WAN debe estar en ella |
| `a route into it with no next hop` | una ruta hacia el túnel necesita la otra dirección de su subred como siguiente salto |
| `an IPsec tunnel already made` | el mismo origen, destino y `remote-id` que otro túnel |

# Vea también

* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — la interfaz de túnel, las tablas, MTU y MSS
* [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0) — el otro túnel cifrado
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — el vecino
