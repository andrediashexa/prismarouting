# IPsec: pantallas, monitoreo y rechazos

Esta página muestra lo que dicen las pantallas, el registro de eventos, el SNMP y la API sobre un túnel IPsec, el cuidado en un equipo que también hace CGNAT y lo que rechaza el `commit check`.


:::info
**En pocas palabras:** `show tunnel tun<n>` da todo sobre un túnel; `show ipsec`, un resumen de todos. La clave precompartida nunca aparece en ninguna pantalla.

:::

# Un túnel en detalle: `show tunnel`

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
| `ike sa` | el estado de la SA del IKE, su edad y el tiempo hasta la renovación |
| `peer now` | la dirección y el puerto del par como lo ve el IKE; aquí, el NAT que tiene delante |
| `child sa` | las SA de datos: los SPI, el estado, la edad y la suite |
| `bytes` | lo que el plano de datos cifró y descifró en esas SA; una renovación empieza SA nuevas desde cero |
| `last failure` | la última negociación que falló en este túnel, en palabras del equipo |

Entre dos equipos Prisma que tienen `tunnel destination`, los dos inician al mismo tiempo, y la pantalla muestra dos SA del IKE. Las dos valen, y es normal.

# Todos los túneles: `show ipsec`

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

# Dónde más seguirlo

| Dónde | Qué muestra |
|-------|-------------|
| `show log kind ipsec` | cada SA del IKE establecida (con la dirección del par, que es como la casa matriz se entera de dónde vino la sucursal), cada SA perdida con el motivo, y cada negociación que falló |
| SNMP  | la `prIpsecTunnelTable` de la PRISMA-ROUTING-MIB tiene una fila por túnel IPsec: el estado de la SA del IKE, el par, la edad, las SA de datos, los bytes y paquetes y la última falla. La plantilla de Zabbix la descubre y abre un problema para un túnel sin SA del IKE |
| API de gestión | `ListTunnels` da lo mismo que `show tunnel`; el túnel en la configuración dice `ike_preshared_key_set`, nunca la clave; `ListIpsecPki`, `ImportIpsecPki` y `DeleteIpsecPki` son el almacén de certificados |

**La clave precompartida nunca aparece.** Toda pantalla (`show running-config`, `show configuration`, `show this`, `show configuration compare`) escribe `<set, not shown>`, y la API nunca la devuelve.

# En un equipo que también hace CGNAT


:::warning
El tráfico de un suscriptor que entra en el túnel se traduce, como en cualquier túnel, a menos que el pool tenga `bypass destination` hacia la red del otro lado. `show tunnel` lo advierte en un equipo con pool.

:::

# Lo que rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `no tunnel ipsec preshared-key or certificate` | el túnel se autentica con clave o con certificado |
| `both a preshared key and a certificate` | una sola forma de autenticarse por túnel |
| `a certificate and no tunnel ipsec ca` | el certificado del par se verifica contra una CA |
| `a certificate this box does not hold` | impórtelo antes con `ipsec pki import` |
| `IKEv1 is refused` | el IKEv1 es obsoleto |
| `3des is refused in an ike-proposal` (y similares) | suites débiles, con el motivo |
| `tunnel underlay vrf on an IPsec tunnel` | el IKE corre en la tabla principal; la WAN tiene que estar en ella |
| `a route into it with no next hop` | la ruta hacia el túnel necesita la otra dirección de su subred como siguiente salto |
| `an IPsec tunnel already made` | mismo origen, mismo destino y mismo `remote-id` que otro túnel |

# Cómo saber si salió bien

`show ipsec`: cada túnel con `ESTABLISHED` y `-` en `last failure`. En `show tunnel tun<n>`, `state up` y `bytes` subiendo mientras pasa el tráfico.

# Ver también

* [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc): la visión general
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): el `bypass destination`
