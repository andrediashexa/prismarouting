# PPPoE: límite de banda, IPv6 y CoA

El límite de banda por suscriptor, el IPv6 y el Disconnect y CoA. Esta página forma parte de [Configuración de PPPoE](/s/wiki/doc/configuracion-de-pppoe-vICaYDQz0M).

## Límite de ancho de banda por suscriptor

El límite de cada sesión viene del RADIUS, en el Access-Accept, en dos atributos propios de Prisma (proveedor 67033, el número IANA del producto):

| Atributo | Número | Tipo | Qué es |
|----------|--------|------|--------|
| `Prisma-Rate-Limit-Down` | 1      | entero | download (del equipo al suscriptor), en kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | entero | upload (del suscriptor al equipo), en kbit/s |

0, o el atributo ausente, significa sin límite en ese sentido. `20000` es 20 Mbit/s. El máximo es 10 Gbit/s.

El `Cisco-AVPair` también se lee cuando el paquete no trae ningún atributo de Prisma (si trae ambos, vale el de Prisma):

| `Cisco-AVPair` | Qué limita |
|--------------|------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-máx> conform-action transmit exceed-action drop` | el download, en bits por segundo |
| `lcp:interface-config=rate-limit input <bps> ...` (el mismo formato) | el upload: `input` es lo que el equipo recibe del suscriptor |
| `lcp:interface-config#1=...` | lo mismo, en la forma numerada |
| `ip:sub-qos-policy-out=<nombre>` o `subscriber:sub-qos-policy-out=<nombre>` | el download del `rate-profile` con ese nombre |
| `ip:sub-qos-policy-in=<nombre>` o `subscriber:sub-qos-policy-in=<nombre>` | el upload del `rate-profile` con ese nombre |

Una política solo trae un nombre; la tasa que significa se configura en el equipo, en `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

Un `Cisco-AVPair` de tasa fuera de esos formatos (un `rate-limit` con `access-group`, sin las acciones, una tasa con sufijo) hace que **ninguna** de las tasas Cisco del paquete valga, y el equipo registra el motivo: medio plan no es un plan. Un nombre sin `rate-profile` deja ese sentido sin límite, también registrado. El `Mikrotik-Rate-Limit` no se lee.

El diccionario para instalar en su servidor RADIUS lo entrega el propio equipo:

```
prisma> show aaa radius dictionary
```

En FreeRADIUS, guarde lo que imprime ese comando como `/usr/share/freeradius/dictionary.prisma` y agregue `$INCLUDE /usr/share/freeradius/dictionary.prisma` al archivo `/etc/freeradius/3.0/dictionary`. En IXC o en otro sistema, registre el proveedor 67033 y los dos atributos de la tabla.

El upload se aplica con un policer en el dataplane, en la interfaz de la propia sesión: lo que excede el límite se descarta. El download, de forma predeterminada, con una cola (la sección siguiente); con `rate-limit download policer`, también con un policer. La ráfaga aceptada (el balde del policer) es medio segundo de la tasa, nunca menos de 15.000 bytes, venga la tasa de los atributos de Prisma o del `Cisco-AVPair`: los números de ráfaga del `Cisco-AVPair` se verifican y no se usan. Medio segundo es lo que permite que **una** conexión TCP, como la de una prueba de velocidad, llegue al plan: con una décima de segundo (0.155.1) llegaba a la mitad (25 Mbit/s en un plan de 50), aunque el UDP pasaba exacto. Hasta la 0.155.0 el balde era ocho veces mayor, y una prueba corta medía entre 7% y 90% por encima del plan. Una sesión sin límite del RADIUS recibe el `rate-limit default` del bloque `pppoe`, si existe.

### Cola o descarte: shaper y policer

De forma predeterminada, el **download** de cada sesión pasa por una cola propia en el dataplane (el shaper): lo que llega por encima del plan espera en la cola y sale al ritmo del plan, en lugar de descartarse. La cola guarda hasta 100 ms del plan (25.000 bytes en un plan de 2 Mbit/s, 250.000 en uno de 20 Mbit/s). Para que un download TCP no la mantenga llena, el equipo descarta un paquete de vez en cuando mientras la espera supera los 15 ms (CoDel). El **upload** sigue con policer: lo que excede el plan se descarta.

Medido en un plan de 20 Mbit/s, el shaper contra el policer:

|     | shaper | policer |
|-----|--------|---------|
| una conexión TCP | 19,3 Mbit/s, 17 retransmisiones | 19,7 Mbit/s, 823 retransmisiones |
| ping durante esa conexión | 25 ms  | 12 ms   |
| cuatro conexiones repartiendo el plan | por igual (Jain 0,994) | desigual (Jain 0,832) |
| UDP a 40 Mbit/s | llega el plan, 19,6 | llega el plan, 20,3 |
| ping durante ese UDP | hasta 104 ms: la cola llena | 12 ms   |

El shaper mide el plan en bytes IP, sin los encabezados PPPoE y Ethernet, por eso una prueba de velocidad TCP lee un poco por debajo de 20 (el máximo es 19,47). Un suscriptor que envía UDP por encima del plan sin parar espera, en su propio tráfico, hasta el tamaño de la cola; el de los demás suscriptores no se ve afectado.

Para volver al policer en el download:

```
prisma# [edit pppoe] rate-limit download policer
```

`no rate-limit download` vuelve al predeterminado. El cambio, en cualquier sentido, reinicia el plano de control PPPoE: todas las sesiones caen y vuelven a marcar, ya con la nueva elección. El `show pppoe summary` indica qué aplica cada sentido.

Un NMS sigue las colas por SNMP, en `prBngShaper`: qué aplica cada sentido, las colas ahora y los paquetes que pasaron, esperaron y fueron descartados, sumados en todo el equipo (vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z)).

Al actualizar un equipo que ya tiene PPPoE, los archivos del plano de control se reescriben en la próxima carga de la configuración. En ese momento las sesiones vuelven a marcar, una vez, y el download pasa al shaper.

## IPv6

Sin ninguna declaración `ipv6`, la sesión sigue siendo solo IPv4, como antes: el CPE que pide IPv6 recibe un rechazo. Con ellas, cada sesión negocia el IPv6CP y recibe dos prefijos:

* **el de la WAN**, un /64, anunciado por Router Advertisement: el CPE arma su propia dirección en él (SLAAC). Viene del `Framed-IPv6-Prefix` del RADIUS cuando este envía uno, y del `ipv6 prefix-pool` cuando no;
* **el delegado**, para la LAN del cliente, entregado por DHCPv6 cuando el CPE lo pide (prefix delegation). Viene del `Delegated-IPv6-Prefix` del RADIUS cuando este envía uno, y del `ipv6 delegated-pool` cuando no.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```

El equipo es `fe80::1` en toda sesión; el router predeterminado del CPE es él. Los dos prefijos se enrutan en el dataplane hacia la sesión: el tráfico IPv6 del suscriptor se enruta, no lo traduce el CGNAT. El límite de ancho de banda de la sesión vale también para IPv6, en el mismo balde que IPv4: un plan de 20 Mbit/s es 20 Mbit/s sumando ambos.

El RADIUS recibe en la contabilización el `Framed-IPv6-Prefix` y el `Framed-Interface-Id` ya en el Accounting-Start, y el `Delegated-IPv6-Prefix` en una actualización intermedia enviada en el momento en que se delega el prefijo.

## Disconnect y CoA

Con `dynamic-authorization`, su RADIUS (o el IXC) puede, sin que el suscriptor vuelva a marcar:

* **tirar una sesión** con un Disconnect-Request, identificándola por `User-Name` o por `Acct-Session-Id`. El equipo responde Disconnect-ACK, la sesión cae y el Stop sale con `Acct-Terminate-Cause = Admin-Reset`;
* **cambiar el límite de ancho de banda** con un CoA-Request con `Prisma-Rate-Limit-Down` y/o `-Up`, o con un `Cisco-AVPair` de tasa: vale de inmediato, en la sesión activa. Un sentido ausente queda como estaba; 0 quita el límite en ese sentido;
* **darle un plazo a la sesión** con `Session-Timeout` en un CoA-Request: cae cuando vence.

Un CoA-Request con un atributo que el equipo no aplica (un `Mikrotik-Rate-Limit`, un `Filter-Id`), una tasa por encima de 10 Gbit/s, un `Cisco-AVPair` de tasa mal formado o un `sub-qos-policy` sin `rate-profile` se rechaza entero con CoA-NAK, y nada cambia. Una solicitud desde una dirección que no es `client`, o con el secreto equivocado, no recibe ninguna respuesta.

La dirección de cada sesión viene del RADIUS (`Framed-IP-Address`) cuando este envía una, y del `address-pool` cuando no. Para que el CGNAT traduzca las sesiones, las direcciones que reciben tienen que estar en el `prefix-inside` de un pool (un pool sin `vrf`, o con `vrf 0`), como las de cualquier suscriptor; una sesión cuya dirección ningún pool cubre se conecta y tiene todo lo que envía descartado. El `commit` revisa cada `address-pool` contra los pools; los `Framed-IP-Address` no los ve. Las direcciones públicas que deben salir sin traducción van en un `deny` del `prefix-list-inside` del pool.

El `commit check` rechaza también todo lo que está en la tabla de abajo, antes de aplicar nada.

# Ver también

* [Configuración de PPPoE](/s/wiki/doc/configuracion-de-pppoe-vICaYDQz0M) — la página que reúne este tema
