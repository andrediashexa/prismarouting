# PPPoE 4: plan de ancho de banda, Disconnect y CoA

Cuarto paso de la guía PPPoE: aplicar a cada suscriptor el plan de ancho de banda que viene del RADIUS y, si quiere, dejar que el RADIUS tire o cambie una sesión en curso.

# 6. El plan de ancho de banda

El plan de cada suscriptor viene del RADIUS, en la respuesta que acepta el login (Access-Accept). Los atributos propios de Prisma (fabricante 67033) son los más simples:

| Atributo | Qué es |
|----------|--------|
| `Prisma-Rate-Limit-Down` | Descarga, en kbit/s (`100000` es 100 Mbit/s) |
| `Prisma-Rate-Limit-Up` | Subida, en kbit/s |

Si su RADIUS ya envía `Cisco-AVPair` (`rate-limit` o `sub-qos-policy`), también se lee. Los formatos aceptados están en la referencia. `Mikrotik-Rate-Limit` no se lee.

El diccionario para instalar en el servidor RADIUS sale del propio equipo:

```
prisma> show aaa radius dictionary
```

Para quien el RADIUS no envía ningún plan, defina un plan por defecto en el bloque `pppoe`. Sin él, esa sesión queda sin límite:

```
prisma# [edit pppoe] rate-limit default 20M/10M
```

## Cómo se aplica el límite

El valor por defecto sirve para la mayoría:

* **Descarga:** pasa por una cola por sesión (**shaper**), que retiene el exceso y lo entrega al ritmo del plan. Con él, una prueba de velocidad TCP llega al plan con pocas retransmisiones y el tráfico queda repartido por igual entre las conexiones del suscriptor.
* **Subida:** pasa por descarte (**policer**): lo que excede el plan se tira.

Para volver al descarte en la descarga, use `rate-limit download policer`. La comparación medida de los dos está en [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M). El límite vale para IPv4 e IPv6 sumados.

# 7. Disconnect y CoA (opcional)

**Disconnect** y **CoA** (Change of Authorization) son pedidos que su RADIUS, o el sistema de gestión detrás de él, le envía al equipo para tirar una sesión o cambiar su plan sin que el suscriptor marque de nuevo. Indique en qué dirección del equipo llegan los pedidos y quién puede enviarlos:

```
prisma# [edit pppoe] top
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] dynamic-authorization listen 198.51.100.2
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
prisma# [edit aaa / radius] top
```

* La dirección del `listen` tiene que ser una que el equipo tenga, fuera de cualquier VRF que no sea la de gestión. El plano de control PPPoE solo la toma cuando inicia. Si no lo logra, Disconnect y CoA quedan sin respuesta sin nada en la pantalla.
* Por eso el `commit` rechaza `listen` en una dirección que el equipo no tiene (`not on this box`) o en una interfaz de otra VRF (`in vrf <nome>`).
* El puerto es el 3799 si usted no indica otro (`port <n>` al final del `listen`).
* Un pedido desde una dirección que no es `client`, o con el secreto equivocado, no recibe respuesta.

| Pedido | Efecto |
|--------|--------|
| Disconnect-Request con `User-Name` o `Acct-Session-Id` | La sesión se cae. El Stop sale con `Acct-Terminate-Cause = Admin-Reset` |
| CoA-Request con `Prisma-Rate-Limit-Down` y/o `-Up` | El plan cambia en el momento, en la sesión activa |
| CoA-Request con `Session-Timeout` | La sesión se cae cuando vence el plazo |

Un CoA con algo que el equipo no aplica se rechaza entero (CoA-NAK) y nada cambia.

# Próximo paso

[PPPoE 5: aplicar y ver la primera sesión](/s/wiki-es/doc/pppoe-5-aplicar-y-ver-la-primera-sesion-3fZvlawGK8)
