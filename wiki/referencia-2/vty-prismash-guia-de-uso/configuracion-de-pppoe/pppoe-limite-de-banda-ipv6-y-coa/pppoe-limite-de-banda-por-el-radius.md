# PPPoE: límite de banda por el RADIUS

Esta página indica cómo su RADIUS informa el plan de banda de cada suscriptor y cómo lo aplica el equipo. Es para quien registra los planes en el RADIUS o en el sistema de gestión (IXC y otros).


:::info
**En pocas palabras:** envíe `Prisma-Rate-Limit-Down` y `Prisma-Rate-Limit-Up`, en kbit/s, en el Access-Accept. El equipo también entiende el `Cisco-AVPair`. El diccionario para instalar en el RADIUS sale de `show aaa radius dictionary`.

:::

# Los atributos de Prisma

El límite de cada sesión viene del RADIUS, en el Access-Accept, en dos atributos propios de Prisma (proveedor 67033, el número IANA del producto):

| Atributo | Número | Tipo | Qué es |
|----------|--------|------|--------|
| `Prisma-Rate-Limit-Down` | 1      | entero | Download (del equipo al suscriptor), en kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | entero | Upload (del suscriptor al equipo), en kbit/s |

* `20000` es 20 Mbit/s.
* 0, o el atributo ausente, significa sin límite en ese sentido.
* El máximo es 10 Gbit/s.

# Instalar el diccionario en el RADIUS

El **diccionario** es el archivo que le enseña al servidor RADIUS el nombre y el número de los atributos. Lo entrega el propio equipo:

```
prisma> show aaa radius dictionary
```

* **En FreeRADIUS:** guarde lo que imprime ese comando como `/usr/share/freeradius/dictionary.prisma` y agregue `$INCLUDE /usr/share/freeradius/dictionary.prisma` al archivo `/etc/freeradius/3.0/dictionary`.
* **En IXC o en otro sistema:** registre el proveedor 67033 y los dos atributos de la tabla.

# El `Cisco-AVPair`

El `Cisco-AVPair` también se lee, cuando el paquete no trae ningún atributo de Prisma. Si trae ambos, vale el de Prisma.

| `Cisco-AVPair` | Qué limita |
|--------------|------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-máx> conform-action transmit exceed-action drop` | El download, en bits por segundo |
| `lcp:interface-config=rate-limit input <bps> ...` (el mismo formato) | El upload: `input` es lo que el equipo recibe del suscriptor |
| `lcp:interface-config#1=...` | Lo mismo, en la forma numerada |
| `ip:sub-qos-policy-out=<nome>` o `subscriber:sub-qos-policy-out=<nome>` | El download del `rate-profile` con ese nombre |
| `ip:sub-qos-policy-in=<nome>` o `subscriber:sub-qos-policy-in=<nome>` | El upload del `rate-profile` con ese nombre |

## Planes por nombre: `rate-profile`

Una política `sub-qos-policy` solo trae un nombre. La tasa que significa se configura en el equipo, en `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

## Lo que invalida el `Cisco-AVPair`

* Un `Cisco-AVPair` de tasa fuera de esos formatos (un `rate-limit` con `access-group`, sin las acciones, una tasa con sufijo) hace que **ninguna** de las tasas Cisco del paquete valga. El equipo registra el motivo: medio plan no es un plan.
* Un nombre sin `rate-profile` deja ese sentido sin límite, también registrado.
* El `Mikrotik-Rate-Limit` no se lee.

# Cómo aplica el límite el equipo

* **Upload:** con un **policer** en el dataplane, en la interfaz de la propia sesión. Un policer es un limitador que descarta lo que excede el límite.
* **Download:** de forma predeterminada, con una **cola** (el shaper, vea [PPPoE: cola o descarte (shaper y policer)](/s/wiki-es/doc/pppoe-cola-o-descarte-shaper-y-policer-4Rvf1Ao66C)). Con `rate-limit download policer`, también con un policer.
* **Sin límite del RADIUS:** la sesión recibe el `rate-limit default` del bloque `pppoe`, si existe.

## La ráfaga aceptada

La **ráfaga** es cuánto deja pasar el policer de una sola vez por encima de la tasa (su "balde"). Es medio segundo de la tasa, nunca menos de 15.000 bytes, venga la tasa de los atributos de Prisma o del `Cisco-AVPair`. Los números de ráfaga del `Cisco-AVPair` se verifican y no se usan.

Por qué medio segundo: es lo que permite que **una** conexión TCP, como la de una prueba de velocidad, llegue al plan.

* Con una décima de segundo (0.155.1), llegaba a la mitad (25 Mbit/s en un plan de 50), aunque el UDP pasaba exacto.
* Hasta la 0.155.0, el balde era ocho veces mayor, y una prueba corta medía entre 7% y 90% por encima del plan.

# Ver también

* [PPPoE: límite de banda, IPv6 y CoA](/s/wiki-es/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) — la página que reúne este tema
* [PPPoE: Disconnect y CoA](/s/wiki-es/doc/pppoe-disconnect-y-coa-yEnhG4jpxC) — cambiar el plan con la sesión activa
