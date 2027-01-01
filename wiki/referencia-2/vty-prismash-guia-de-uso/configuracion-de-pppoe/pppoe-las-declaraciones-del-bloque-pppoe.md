# PPPoE: las declaraciones del bloque pppoe

Esta página lista todo lo que acepta el bloque `pppoe`: dónde atiende el equipo, qué direcciones entrega, cómo autentica y el plan predeterminado. Úsela como consulta al armar o ajustar el BNG.


:::info
**En pocas palabras:** `interface` y `gateway` son obligatorios. Lo demás tiene valor predeterminado. Los servidores RADIUS **no** van aquí: van en `aaa` > `radius`.

:::

# Un ejemplo comentado

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
```

Aquí el equipo atiende en la `enp2s0`, es `100.64.0.1` en cada sesión, entrega direcciones de `100.64.0.10` a `100.64.3.250` a quien no recibe una del RADIUS, y pasa `8.8.8.8` como DNS. Sin nada más, ofrece PAP, CHAP y MS-CHAPv2, acepta hasta 16.000 sesiones y usa MTU 1492.


:::warning
Todo cambio en este bloque reinicia el plano de control PPPoE: **todas las sesiones caen** y los CPE vuelven a marcar.

:::

# Dónde atender y qué dirección entregar

| Declaración | Qué hace |
|-------------|----------|
| `interface <nome>` | Una interfaz de acceso: la placa, o una subinterfaz de ella con **una** etiqueta VLAN (`vlan <id>` en el bloque de la subinterfaz). Puede haber varias, todas de la misma placa. |
| `gateway <endereço>` | La dirección del equipo en cada sesión (la dirección local del IPCP, la parte del PPP que negocia el IPv4). Obligatoria. |
| `address-pool <prefixo>` o `<primeiro>-<último>` | Direcciones para quien no recibe `Framed-IP-Address` del RADIUS. Hasta 16. |
| `dns <endereço>` | Un resolvedor entregado al CPE. Hasta 2. |

La dirección de cada sesión viene del RADIUS (`Framed-IP-Address`) cuando este envía una, y del `address-pool` cuando no.


:::warning
**La dirección de la sesión tiene que estar cubierta por un pool del CGNAT.** Para que el CGNAT traduzca las sesiones, las direcciones que reciben tienen que estar en el `prefix-inside` de un pool (un pool sin `vrf`, o con `vrf 0`), como las de cualquier suscriptor. Una sesión cuya dirección ningún pool cubre se conecta y tiene todo lo que envía descartado.

El `commit` revisa cada `address-pool` contra los pools; los `Framed-IP-Address` no los ve. Las direcciones públicas que deben salir sin traducción van en un `deny` del `prefix-list-inside` del pool.

:::

# Autenticación y límites de la sesión

| Declaración | Qué hace |
|-------------|----------|
| `authentication pap chap mschap-v2` | Los métodos de contraseña ofrecidos al CPE. Los tres, si se omite. |
| `local-user <nome> password <senha>` | Un usuario local, para laboratorio sin RADIUS. |
| `ac-name <nome>` | El nombre del concentrador en el PADO (la respuesta del equipo al CPE que busca un concentrador). `prisma-routing`, si se omite. |
| `session-limit <n>` | Como máximo esa cantidad de sesiones. 16.000, si se omite. Vea más abajo. |
| `mtu <576-1500>` | MTU y MRU del PPP, el paquete más grande que pasa por la sesión. 1492, si se omite. |
| `tcp-mss <536-1460>` | Limita el MSS del TCP (el trozo de datos más grande por paquete) en cada sesión. En el IPv6 de la sesión, 20 bytes por debajo. |

**Sobre el** `**session-limit**`**.** Cada sesión es una interfaz en el dataplane, y el segmento de estadísticas se dimensiona para ese número en el arranque, a partir de la configuración guardada. Por eso:

* el `commit` rechaza más de 100.000 (el máximo medido) y más de lo que la RAM del equipo permite que el segmento soporte;
* hasta el próximo reinicio, el equipo acepta solo lo que soporta el segmento en uso, y el `show pppoe summary` lo indica.

# Plan de banda predeterminado

| Declaración | Qué hace |
|-------------|----------|
| `rate-limit default <download>/<upload>` | El límite de ancho de banda de una sesión para la cual el RADIUS no envió ninguno, en kbit/s o con K, M o G (`20M/10M`). Sin él, esa sesión no tiene límite. |
| `rate-limit download shaper` o `policer` | Cómo se aplica el límite de download: por una cola (shaper, el predeterminado) o por descarte (policer). |
| `rate-limit upload shaper` o `policer` | Lo mismo para el upload. Policer, si se omite. |

La diferencia entre cola y descarte está en [PPPoE: cola o descarte (shaper y policer)](/s/wiki-es/doc/pppoe-cola-o-descarte-shaper-y-policer-4Rvf1Ao66C).

# IPv6

| Declaración | Qué hace |
|-------------|----------|
| `ipv6 prefix-pool <prefixo>` | Habilita IPv6 en las sesiones. Cada sesión recibe un /64 de este prefijo como WAN, anunciado por RA (SLAAC: el CPE arma su propia dirección). De /16 a /64. Hasta 16. |
| `ipv6 delegated-pool <prefixo> length <n>` | Un prefijo `/n` de este para cada sesión, delegado por DHCPv6 (prefix delegation) para la LAN del cliente. Hasta 16. |
| `ipv6 dns <endereço>` | Un resolvedor IPv6 entregado al CPE, en el RA y en el DHCPv6. Hasta 2. |
| `ipv6 enable` | Habilita IPv6 sin pool: los prefijos vienen solo del RADIUS. |

Cómo usan las sesiones esos prefijos está en [PPPoE: IPv6 en las sesiones](/s/wiki-es/doc/pppoe-ipv6-en-las-sesiones-uthDvcEkVE).

# Deshacer

* `no <declaração>` deshace cada una.
* `no pppoe`, en la raíz del modo de configuración, elimina el bloque entero y apaga el plano de control PPPoE en el `commit`.

# El RADIUS cambió de lugar

El RADIUS ya no está dentro del `pppoe`: está en `aaa` > `radius`. Escribir `radius ...` dentro del `pppoe` se rechaza, y el equipo indica el lugar nuevo.

Un equipo que viene de la 0.154.0 con `radius server ...` en el bloque `pppoe` no necesita nada. Al cargar la configuración guardada, cada una de esas líneas se convierte en la equivalente en `aaa` > `radius`, con el mismo secreto y en el mismo orden (el primer servidor recibe `priority 1`). El equipo advierte línea por línea y regraba el archivo.

# Ver también

* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — la visión general
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki-es/doc/pppoe-servidores-radius-aaa-radius-lbjUBAEFFK) — quién autentica las sesiones
* [PPPoE: qué rechaza el commit](/s/wiki-es/doc/pppoe-que-rechaza-el-commit-Q2jHZ7HHvm) — lo que el equipo no acepta en este bloque
