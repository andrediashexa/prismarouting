# NAT64 en un par activo/standby

Esta página muestra lo que un pool NAT64 necesita de más cuando funciona en un par de equipos activo/standby: un gateway IPv6 que sigue al equipo maestro.


:::info
**En pocas palabras:** el par funciona como en IPv4. No se sincroniza nada entre los equipos. La diferencia es que usted necesita un router virtual IPv6 en el VRRP, con el link-local primero.

:::

# Lo que ya funciona igual que en IPv4

No se sincroniza nada entre los equipos. En un pool determinístico, los dos ponen el mismo prefijo en la misma dirección pública y en el mismo bloque, porque el bloque se calcula a partir de la configuración.

`subscriber-length` y `nat64-prefix` entran en la comparación de mapeo del par. Así, `show cgnat ha` y el rechazo del commit en un par divergente tienen en cuenta los dos.

# El gateway IPv6 que sigue al maestro

**VRRP** es el protocolo en el que dos equipos comparten una dirección de gateway "virtual": el maestro responde por ella. Una dirección IPv6 bajo un `vrrp <vrid>` en la interfaz de los suscriptores crea el router virtual IPv6 de ese id. Usa la prioridad, el seguimiento y el preempt del IPv4:

```
interface enp2s0
 ipv6 address 2001:db8:ffff::2/64
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:ffff::1
 vrrp 1 priority 200
 vrrp 1 track enp1s0 decrement 150
 exit
```

Precauciones:

* **El link-local primero** (RFC 5798). Es hacia él que los suscriptores, o el BNG frente a ellos, apuntan la ruta. El `commit check` rechaza un router IPv6 sin link-local.
* **Los anuncios de router del equipo no son del router virtual.** Un suscriptor que toma la ruta por defecto de un anuncio apunta al link-local del propio equipo, que no cambia de lugar en una conmutación. Apunte al link-local virtual.
* **El seguimiento es por familia.** Un router IPv4 que sigue un lado de suscriptores solo IPv6 nunca lo ve activo, y el `commit check` avisa. Dé una dirección IPv4 a ese lado o siga otra cosa.
* En un par en el que todos los routers virtuales son IPv4, el `commit check` avisa sobre cada pool NAT64: el gateway de los suscriptores IPv6 no seguiría al maestro.

# Qué pasa en una conmutación

Medido en laboratorio con un suscriptor solo IPv6: el tráfico traducido volvió entre 2,8 y 4,0 segundos después de desconectar un cable de uplink, de detener un dataplane y de matar un dataplane. Volvió siempre con la misma dirección pública y en un puerto del mismo bloque.

Las conexiones abiertas se caen, como en IPv4: un flujo UDP vuelve en un puerto nuevo del mismo bloque; una conexión TCP se reinicia.


:::info
**Un pool NAT64** `**mode bpa**` **en un par no tiene esta medida.** Como en un pool BPA IPv4, el nuevo maestro asigna desde cero. Por eso el bloque del suscriptor, y quizá la dirección, cambia en una conmutación.

:::

# Ver también

* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc): el paso a paso del par
* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS)
