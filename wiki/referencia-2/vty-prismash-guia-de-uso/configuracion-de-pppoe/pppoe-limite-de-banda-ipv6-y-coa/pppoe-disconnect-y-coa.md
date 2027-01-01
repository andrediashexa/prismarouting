# PPPoE: Disconnect y CoA

Esta página muestra lo que su RADIUS (o el IXC) puede cambiar en una sesión activa, sin que el suscriptor vuelva a marcar: tirarla, cambiar el plan o darle un plazo.


:::info
**En pocas palabras:** habilite `dynamic-authorization listen` y registre cada servidor en `dynamic-authorization client`. Una solicitud con algo que el equipo no aplica se rechaza entera con CoA-NAK; una solicitud de quien no es `client` no recibe respuesta.

:::

# Habilitar

```
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
```

El equipo empieza a escuchar en `10.0.0.1`, puerto 3799, y solo acepta solicitudes de `192.0.2.10` con ese secreto. Habilitar el `dynamic-authorization` reinicia el plano de control PPPoE (todas las sesiones caen una vez). Las declaraciones completas están en [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki-es/doc/pppoe-servidores-radius-aaa-radius-lbjUBAEFFK).

# Lo que puede pedir el RADIUS

| Solicitud | Cómo | Qué pasa |
|-----------|------|----------|
| **Tirar una sesión** | Disconnect-Request, identificándola por `User-Name` o por `Acct-Session-Id` | El equipo responde Disconnect-ACK, la sesión cae y el Stop sale con `Acct-Terminate-Cause = Admin-Reset`. |
| **Cambiar el límite de banda** | CoA-Request con `Prisma-Rate-Limit-Down` y/o `-Up`, o con un `Cisco-AVPair` de tasa | Vale de inmediato, en la sesión activa. Un sentido ausente queda como estaba; 0 quita el límite en ese sentido. |
| **Darle un plazo a la sesión** | `Session-Timeout` en un CoA-Request | La sesión cae cuando vence. |

# Lo que se rechaza

Un CoA-Request se rechaza **entero** con CoA-NAK, y nada cambia, cuando trae:

* un atributo que el equipo no aplica (un `Mikrotik-Rate-Limit`, un `Filter-Id`);
* una tasa por encima de 10 Gbit/s;
* un `Cisco-AVPair` de tasa mal formado;
* un `sub-qos-policy` sin `rate-profile`.

Una solicitud desde una dirección que no es `client`, o con el secreto equivocado, **no recibe ninguna respuesta**.

# Cómo saber si salió bien

* Después de un CoA de banda, `show pppoe sessions` muestra el nuevo límite en la columna download/upload de la sesión.
* Después de un Disconnect, la sesión desaparece de `show pppoe sessions` y el RADIUS recibe el Accounting-Stop con `Admin-Reset`.

# Ver también

* [PPPoE: límite de banda, IPv6 y CoA](/s/wiki-es/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) — la página que reúne este tema
* [PPPoE: qué rechaza el commit](/s/wiki-es/doc/pppoe-que-rechaza-el-commit-Q2jHZ7HHvm) — los rechazos del `dynamic-authorization`
