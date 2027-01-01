# PPPoE: límite de banda, IPv6 y CoA

Esta página reúne lo que el RADIUS decide sobre cada sesión PPPoE: el plan de banda, el IPv6 y los cambios con la sesión activa (Disconnect y CoA). Forma parte de [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M).


:::info
**En pocas palabras:** el RADIUS envía, en el Access-Accept, el límite de ancho de banda y, si los hay, los prefijos IPv6 de la sesión. Después, con `dynamic-authorization`, puede cambiar el límite o tirar la sesión sin que el suscriptor vuelva a marcar.

:::

# Un ejemplo de plan

Un Access-Accept con `Prisma-Rate-Limit-Down = 20000` y `Prisma-Rate-Limit-Up = 10000` le da a la sesión 20 Mbit/s de download y 10 Mbit/s de upload. En el equipo:

* el **upload** pasa por un policer: lo que excede los 10 Mbit/s se descarta;
* el **download** pasa por una cola (el shaper): lo que llega por encima de 20 Mbit/s espera y sale al ritmo del plan;
* el IPv6 de la sesión, si está habilitado, comparte el mismo límite con el IPv4.

Una sesión para la cual el RADIUS no envió límite recibe el `rate-limit default` del bloque `pppoe`, si existe.

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [PPPoE: límite de banda por el RADIUS](/s/wiki-es/doc/pppoe-limite-de-banda-por-el-radius-d7CmnXyPZs) | Los atributos que envía el RADIUS, el `Cisco-AVPair`, el diccionario y la ráfaga aceptada |
| [PPPoE: cola o descarte (shaper y policer)](/s/wiki-es/doc/pppoe-cola-o-descarte-shaper-y-policer-4Rvf1Ao66C) | Cómo se encola el download, qué se midió y cómo volver al policer |
| [PPPoE: IPv6 en las sesiones](/s/wiki-es/doc/pppoe-ipv6-en-las-sesiones-uthDvcEkVE) | Los dos prefijos de cada sesión y de dónde vienen |
| [PPPoE: Disconnect y CoA](/s/wiki-es/doc/pppoe-disconnect-y-coa-yEnhG4jpxC) | Tirar una sesión, cambiar el plan o darle un plazo, desde el RADIUS |

# Ver también

* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — la página que reúne este tema
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki-es/doc/pppoe-servidores-radius-aaa-radius-lbjUBAEFFK) — el `rate-profile` y el `dynamic-authorization`
