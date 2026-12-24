# Configuración de PPPoE

Esta página es la referencia del bloque `pppoe` y del bloque `aaa` > `radius`: el equipo termina las sesiones PPPoE de los suscriptores, autentica a cada uno en su RADIUS, limita el ancho de banda de cada sesión y traduce su tráfico por el CGNAT, como lo hace con un suscriptor detrás de una interfaz `inside`. Indica qué hace cada declaración, qué rechaza el equipo y cómo leer las sesiones. Para poner el equipo en el aire como BNG por primera vez, en orden, vea [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB).

```
prisma> configure
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <secreto> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <secreto> priority 2
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
prisma# [edit] commit
```

El `commit` genera la configuración del plano de control PPPoE a partir de la candidata y la pone en marcha. Como todo lo demás, el cambio entra en el `rollback`, en el `commit confirmed` y en el trail de auditoría. Los archivos que lee el plano de control los genera el equipo y se reescriben en cada commit; no se editan a mano.


:::warning
Todo cambio en el bloque `pppoe` reinicia el plano de control PPPoE: **todas las sesiones caen** y los CPE vuelven a marcar. El reenvío de los demás suscriptores, el enrutamiento y la VTY no se ven afectados. Un cambio solo en `aaa` > `radius` (un servidor más, otro modo, otro tiempo) **no tira a nadie**: el plano de control relee la configuración del RADIUS con las sesiones activas. Las excepciones son el primer servidor (el PPPoE pasa de usuarios locales a RADIUS) y el `dynamic-authorization`, que reinician.

:::

## Declaraciones

| Declaración | Qué hace |
|-------------|----------|
| `interface <nombre>` | una interfaz de acceso: la placa, o una subinterfaz de ella con **una** etiqueta VLAN (`vlan <id>` en el bloque de la subinterfaz). Puede haber varias, todas de la misma placa |
| `gateway <dirección>` | la dirección del equipo en cada sesión (la dirección local del IPCP). Obligatoria |
| `address-pool <prefijo>` o `<primera>-<última>` | direcciones para quien el RADIUS no envía `Framed-IP-Address`. Hasta 16 |
| `dns <dirección>` | un resolvedor entregado al CPE. Hasta 2 |
| `authentication pap chap mschap-v2` | los métodos ofrecidos; los tres si se omite |
| `session-limit <n>` | como máximo esa cantidad de sesiones; 16.000 si se omite. Cada sesión es una interfaz en el dataplane, y el segmento de estadísticas se dimensiona para ese número en el arranque, a partir de la configuración guardada. El `commit` rechaza más de 100.000 (el máximo medido) y más de lo que la RAM del equipo permite que el segmento soporte; hasta el próximo reinicio, el equipo acepta solo lo que soporta el segmento en uso, y el `show pppoe summary` lo indica |
| `mtu <576-1500>` | MTU y MRU del PPP; 1492 si se omite |
| `tcp-mss <536-1460>` | limita el MSS del TCP en cada sesión; en el IPv6 de la sesión, 20 bytes por debajo |
| `rate-limit default <download>/<upload>` | el límite de ancho de banda de una sesión para la cual el RADIUS no envió ninguno, en kbit/s o con K, M o G (`20M/10M`); sin él, esa sesión no tiene límite |
| `rate-limit download shaper` o `policer` | cómo se aplica el límite de download: por una cola (shaper, el predeterminado) o por descarte (policer). Vea [Cola o descarte](#cola-o-descarte-shaper-y-policer) |
| `rate-limit upload shaper` o `policer` | lo mismo para el upload; policer si se omite |
| `ac-name <nombre>` | el nombre del concentrador en el PADO; `prisma-routing` si se omite |
| `local-user <nombre> password <contraseña>` | un usuario local, para laboratorio sin RADIUS |
| `ipv6 prefix-pool <prefijo>` | habilita IPv6 en las sesiones; cada sesión recibe un /64 de este prefijo como WAN, anunciado por RA (SLAAC). De /16 a /64. Hasta 16 |
| `ipv6 delegated-pool <prefijo> length <n>` | un prefijo `/n` de este para cada sesión, delegado por DHCPv6 (prefix delegation) para la LAN del cliente. Hasta 16 |
| `ipv6 dns <dirección>` | un resolvedor IPv6 entregado al CPE, en el RA y en el DHCPv6. Hasta 2 |
| `ipv6 enable` | habilita IPv6 sin pool: los prefijos vienen solo del RADIUS |

`no <declaración>` deshace cada una; `no pppoe`, en la raíz del modo de configuración, elimina el bloque entero y apaga el plano de control PPPoE en el `commit`.

El RADIUS ya no está dentro del `pppoe`: está en `aaa` > `radius`, más abajo. Escribir `radius ...` dentro del `pppoe` se rechaza indicando el lugar nuevo. Un equipo que viene de la 0.154.0 con `radius server ...` en el bloque `pppoe` no necesita nada: al cargar la configuración guardada, cada una de esas líneas se convierte en la equivalente en `aaa` > `radius`, con el mismo secreto, en el mismo orden (el primer servidor recibe `priority 1`), y el equipo advierte línea por línea y regraba el archivo.

## RADIUS: `aaa` > `radius`

| Declaración | Qué hace |
|-------------|----------|
| `server <dirección> secret <secreto> [auth-port <n>] [acct-port <n>] [role auth\|acct\|both] [priority <1-255>]` | un servidor. Puertos 1812 y 1813 si se omiten. `role auth` solo autentica, `role acct` solo recibe contabilización, `both` (el predeterminado) ambos. `priority`: el menor se intenta primero; sin ella, el servidor va después del último. Hasta 8 |
| `mode failover` o `mode round-robin` | cómo se usan los servidores; `failover` si se omite |
| `timeout <1-60>` | segundos que una solicitud espera respuesta; 3 si se omite |
| `retries <0-10>` | reenvíos al mismo servidor antes de pasar al siguiente; 1 si se omite |
| `dead-time <1-3600>` | segundos que un servidor que no respondió queda fuera; 30 si se omite |
| `nas-identifier <nombre>` | el NAS-Identifier enviado; `prisma-routing` si se omite |
| `interim-interval <segundos>` | actualizaciones intermedias de contabilización: 0 (ninguna) o de 60 a 86400; 300 si se omite |
| `dynamic-authorization listen <dirección> [port <n>]` | dónde el equipo recibe Disconnect y CoA (RFC 5176); puerto 3799 si se omite |
| `dynamic-authorization client <dirección> secret <secreto>` | un servidor que puede enviar Disconnect y CoA, con su secreto. Hasta 16 |
| `rate-profile <nombre> down <tasa> up <tasa>` | las tasas que significa un `sub-qos-policy` del `Cisco-AVPair` con ese nombre (más abajo). Hasta 64 |

`**failover**`: toda solicitud va al servidor de menor `priority`. Si no responde en `timeout` segundos, `retries` veces, la solicitud va al siguiente, y el que no respondió queda fuera durante `dead-time` segundos: el próximo suscriptor ya va directo al siguiente. Con los valores predeterminados, un servidor caído le cuesta 6 segundos a **un** suscriptor y ninguno a los demás. Pasado el `dead-time`, vuelve a ser el primero. Dos servidores con la misma `priority` reparten la carga entre sí.

`**round-robin**`: cada solicitud va al siguiente servidor activo, en rotación. Los Accounting-Start también se turnan; los Interim y el Stop de una sesión van siempre al servidor que recibió su Start.

La contabilización sigue la misma elección, entre los servidores que reciben contabilización; los Interim y el Stop de una sesión van al servidor que recibió su Start, mientras este responda. Sin ningún servidor de contabilización (todos `role auth`), la contabilización queda desactivada, y el `show pppoe summary` lo indica.

Una sesión nunca se tira porque la contabilización se quedó sin respuesta.

```
prisma# [edit aaa / radius] server 192.0.2.10 secret <secreto> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <secreto> priority 2
prisma# [edit aaa / radius] server 192.0.2.20 secret <secreto> role acct priority 3
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <secreto>
```

PPPoE tiene dos páginas propias:

| Página | Qué trae |
|--------|----------|
| [PPPoE: límite de banda, IPv6 y CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) | plan de banda, IPv6, Disconnect y CoA |
| [PPPoE: sesiones, historial y registro](/s/wiki/doc/pppoe-sesiones-historial-y-registro-GbLU5TFIXq) | las sesiones, el historial y `show log` |

## Qué rechaza el commit

| Situación | Por qué |
|-----------|---------|
| sin `interface`, sin `gateway` | el plano de control no tendría dónde atender ni qué dirección usar |
| sin servidor en `aaa` > `radius` y sin `local-user` | nadie para autenticar |
| sin `address-pool` y sin RADIUS | nadie para entregar dirección |
| `ipv6` sin `ipv6 prefix-pool` y sin RADIUS | ninguna sesión tendría prefijo de WAN, y sin él el CPE no pide el delegado |
| dos pools IPv6 que se superponen | el mismo prefijo iría a dos suscriptores |
| servidores en `aaa` > `radius`, ninguno que autentique (todos `role acct`) | nadie para autenticar |
| `dynamic-authorization listen` sin `client`, o `client` sin `listen` | nadie podría firmar una solicitud, o no habría dónde recibirla |
| interfaces de acceso en dos placas | el PPPoE del dataplane responde desde una sola MAC |
| una subinterfaz con dos etiquetas (QinQ) | el PPPoE del dataplane lee una sola etiqueta |
| una subinterfaz sin `vlan <id>` en su bloque | no habría etiqueta en la que atender |
| dos interfaces de acceso con la misma VLAN | las dos serían el mismo puerto |
| una interfaz que el dataplane no tiene | nada que atender en ella |
| un `address-pool` con cualquier parte fuera del `prefix-inside` de todo pool del CGNAT (y fuera de todo `deny` de un `prefix-list-inside`), o un cambio en el CGNAT que lo deje así | esos suscriptores se conectarían y tendrían todo su tráfico descartado |
| `dynamic-authorization listen` en una dirección que el equipo no tiene, o en una interfaz de una VRF que no es la de gestión | el receptor no se abriría, y Disconnect y CoA quedarían sin respuesta sin nada en pantalla |
| un secreto con espacio, coma, comillas o `#` (rechazado ya al escribirlo) | rompería la configuración generada |

## Los secretos del RADIUS

El secreto de cada servidor y de cada `client` queda en la configuración guardada, para que un `rollback` pueda restaurarlo, y **nunca aparece en pantalla**: `show running-config`, `show configuration` y `show configuration compare` muestran `<set, not shown>`. En un `compare`, cambiar el secreto aparece como una línea eliminada y una agregada, ninguna de las dos con el valor. La contraseña de un `local-user` se trata de la misma manera.

## Cómo verificar

```
prisma> show pppoe summary
prisma> show pppoe sessions
```

El resumen debe decir `running` y contar las sesiones activas; cada suscriptor que marcó aparece en `show pppoe sessions` con la dirección que recibió. En su RADIUS, cada sesión deja un Accounting-Start, las actualizaciones intermedias con los bytes de la sesión y, al caer, un Accounting-Stop.


:::info
QinQ y la alta disponibilidad de las sesiones todavía no existen. Una sesión es siempre IPv4 con IPv6 opcional: solo IPv6 no existe. El shaper tiene una cola por sesión, no una por conexión: un UDP por encima del plan hace esperar el resto del tráfico del propio suscriptor.

:::

## Ver también

* [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB) — la primera vez, en orden, del puerto de acceso al primer suscriptor
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — el pool que traduce las sesiones
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el `prefix-inside` que cubre las direcciones de las sesiones
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la subinterfaz con la VLAN de acceso
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo aplicar lo que se configuró aquí
