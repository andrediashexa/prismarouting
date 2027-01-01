# Par: pools iguales y VRRP en los dos puertos

Esta página cubre los dos primeros pasos del par: dejar los pools iguales en los dos equipos y declarar los routers virtuales en los puertos interno y externo.

# 1. Los mismos pools en los dos equipos

Configure los pools de CGNAT **exactamente iguales** en los dos equipos en estos campos:

* prefijos internos y externos (escritos o tomados de una `prefix-list`);
* `block-size`, `ports`, `policy`, `mode`, `reserve` y las VRF;
* en un pool NAT64, también `subscriber-length` y `nat64-prefix`.

Son los campos que deciden dónde cae cada suscriptor.


:::warning
**Dos equipos que no coinciden en esos campos fallan en silencio.** La conmutación pone a los suscriptores en bloques que el otro nunca usó, y ninguno de los dos registra nada anormal.

:::

Lo que no afecta el mapeo puede diferir sin problema: timeouts, ALGs, clamp de TCP, listas de bypass, límites de sesión y de tasa, reenvíos de puertos, `block-stride`, alarma de utilización.

Cómo configurar cada campo está en [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).

# 2. `vrrp` en los puertos interno y externo

En cada puerto que los vecinos usan como gateway, declare un router virtual (RFC 5798). Dele una dirección de servicio que **ninguno de los dos equipos** tenga como dirección propia. Cada equipo mantiene su propia dirección en el puerto; la dirección de servicio es la que se mueve.

**En el equipo A:** prioridad mayor, y cada puerto monitoreando (`track`) al otro.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.252/22
  vrrp 1 address 100.64.3.254
  vrrp 1 priority 200
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.2/29
  vrrp 2 address 198.51.100.1
  vrrp 2 priority 200
  vrrp 2 track enp1s0 decrement 150
  exit
```

**En el equipo B:** los **mismos números de router virtual y las mismas direcciones de servicio**, con la dirección propia de cada puerto y una prioridad **diferente**. La predeterminada, 100, sirve.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.253/22
  vrrp 1 address 100.64.3.254
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.3/29
  vrrp 2 address 198.51.100.1
  vrrp 2 track enp1s0 decrement 150
  exit
```

| Línea | Rango | Qué hace por usted |
|-------|-------|--------------------|
| `vrrp <id> address <A.B.C.D>` | id de 1 a 255 | la dirección que los suscriptores (o el upstream) usan como gateway. Responde ARP con la MAC virtual `00:00:5e:00:01:<id>`, que cambia de equipo junto con ella |
| `vrrp <id> priority <n>` | 1 a 254, predeterminado 100 | quién se queda con el servicio: gana la mayor |
| `vrrp <id> track <interface> decrement <n>` | 1 a 254 | si la interfaz monitoreada se cae, el equipo anuncia la prioridad menos `n`. Con 200 y `decrement 150`, el equipo A baja a 50 y pierde ante los 100 del B |

# Tres reglas del VRRP

* **Sin** `**track**`**, el par sobrevive a un equipo muerto y no a un equipo sordo.** Un equipo que perdió el upstream y sigue vivo seguiría con la dirección interna, recibiendo a los suscriptores y sin tener adónde enviarlos.
* **Use prioridades diferentes.** Prioridades iguales funcionan, pero quien decide es el direccionamiento, no usted: la RFC desempata por la dirección mayor.
* **El intervalo de anuncio no es configurable.** Es el predeterminado de la RFC, un segundo, y tiene que ser igual en los dos equipos. La toma tarda alrededor de tres segundos y medio.

# Pool NAT64 en el par: el gateway IPv6

Un [pool NAT64](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) en el par también necesita el gateway IPv6. Una dirección IPv6 en `vrrp <id> address` crea, junto al router IPv4, el router virtual IPv6 del mismo id, con la misma prioridad, el mismo `track` y el mismo `preempt`.

* La primera dirección IPv6 tiene que ser una link-local (por ejemplo `vrrp 1 address fe80::1`, antes de la global). El `commit check` rechaza un router IPv6 sin ella.
* Es a esa link-local adonde los suscriptores IPv6, o el BNG delante de ellos, apuntan el gateway.
* Su MAC virtual es `00:00:5e:00:02:<id>`.
* El `track` es por familia: un router IPv4 que monitorea una interfaz sin dirección IPv4 nunca la ve activa, y el `commit check` avisa nombrando la interfaz.


:::info
**La dirección virtual no responde ping.** El equipo no activa el modo *accept*, y la RFC 5798 indica no responder ICMP en ese caso. El reenvío **a través** de ella funciona normalmente. Su monitoreo debe hacer ping a la dirección propia de cada equipo, que es lo que dice si está vivo.

:::

# Próximo paso

[Par: commit, save y la copia del peer.conf](/s/wiki-es/doc/par-commit-save-y-la-copia-del-peerconf-Aun8heogeb)
