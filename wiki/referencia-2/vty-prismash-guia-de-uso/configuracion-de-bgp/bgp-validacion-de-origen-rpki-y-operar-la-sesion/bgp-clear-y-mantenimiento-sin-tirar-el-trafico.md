# BGP: clear y mantenimiento sin tirar el tráfico

Esta página muestra cómo reiniciar una sesión BGP y cómo sacar el equipo del camino del tráfico antes de un mantenimiento, sin que los clientes sientan la caída.


:::info
**En pocas palabras:** `clear bgp <dirección>` reinicia la sesión (exige una cuenta de administrador). `bgp graceful-shutdown` hace que el tráfico se desvíe hacia otros caminos antes del mantenimiento; `no bgp graceful-shutdown` lo deshace.

:::

# `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

| Comando | Qué hace |
|---------|----------|
| `clear bgp <dirección>` | Reinicia la sesión y vuelve a tomar las rutas. |
| `clear bgp <dirección> soft in` | Vuelve a aplicar la política de entrada sin tirar la sesión. Exige `soft-reconfiguration inbound` (vea [BGP: leer la sesión cuando algo está mal](/s/wiki-es/doc/bgp-leer-la-sesion-cuando-algo-esta-mal-jTI3yg5x9R)). |

Es operacional: no cambia nada en disco. Exige una cuenta de administrador, porque reiniciar una sesión es una caída a propósito.

# Mantenimiento sin tirar el tráfico

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

El **graceful shutdown** (RFC 8326) hace que el tráfico se **desvíe** en lugar de caer:

* los anuncios de este equipo salen marcados con la community de graceful shutdown;
* las rutas que recibió este equipo pasan a tener preferencia local cero.

Es decir, deja de ser el camino preferido, y quien tenga otro camino lo asume. Después del mantenimiento, `no bgp graceful-shutdown` deshace las dos cosas.

# Cómo saber si salió bien


:::info
Verifique por el efecto, no por el texto:

* `show bgp <prefijo>` **en el vecino** debe mostrar la community `gracefulShutdown`;
* `show bgp <prefijo>` **aquí** debe mostrar preferencia local 0.

Si la configuración tiene la línea y el vecino no ve la community, la sesión todavía no volvió a anunciar.

:::

# Ver también

* [BGP: validación de origen (RPKI) y operar la sesión](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-y-operar-la-sesion-hKd8B2WxC8): la página que reúne este tema
