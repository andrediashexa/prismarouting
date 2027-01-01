# BGP: leer la sesión cuando algo está mal

Esta página muestra qué escribir cuando una sesión BGP no está haciendo lo que debería, y cómo leer cada respuesta. Es para el NOC durante un incidente.


:::info
**En pocas palabras:** `show bgp summary` le dice las sesiones **y** si los prefijos llegaron al reenvío. `received-routes` solo funciona con `soft-reconfiguration inbound`. Si la respuesta es `FRR is not answering`, el problema es el plano de control de **su** equipo, no el vecino.

:::

# `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

**La última línea es la que existe solo aquí.** Una sesión Established que transporta 412 prefijos responde **otra** pregunta. Quien reenvía es la tabla del dataplane, y un prefijo que el enrutamiento tiene y el dataplane no recibió no mueve ningún paquete. Cuando los dos discrepan:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

El conteo es del total, no por sesión. La tabla de reenvío no guarda por qué sesión llegó la ruta, y un número por vecino allí no se sostendría.

En un hub, las sesiones aceptadas de un rango de escucha aparecen marcadas con `*`, y una línea más las cuenta contra el límite:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

# Lo que envió el vecino: `received-routes`

| Comando | Qué muestra |
|---------|-------------|
| `show bgp neighbor <dirección> received-routes` | Lo que envió el vecino **antes** de la política de entrada. Solo existe con `soft-reconfiguration inbound`. |
| `show bgp neighbor <dirección> routes` | Lo que sobrevivió a la política de entrada, que el equipo siempre tiene. |

Sin `soft-reconfiguration inbound`, la tabla de `received-routes` saldría vacía de todos modos. "No recibí rutas" y "no las estoy guardando" son respuestas diferentes durante un incidente, por eso el equipo rechaza y explica:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <dirección> soft in` rechaza por el mismo motivo, y ofrece la salida que siempre funciona: reiniciar la sesión y volver a tomar las rutas.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

Los dos rechazos caben en el ancho de la consola (79 columnas), también con un vecino IPv6: el veredicto **empieza por la dirección**, sin la palabra `neighbour` delante, para no salirse de la pantalla.

# Cuando quien no responde es el enrutamiento

Son **tres** respuestas, no dos. "El vecino no guarda" es una lectura de la configuración vigente; en un equipo cuyo enrutamiento no responde, no hay ninguna lectura. Decir allí que falta el `soft-reconfiguration inbound` lo mandaría a agregar una línea que el equipo quizás ya tiene, para un daemon que no está activo.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

El `clear bgp <dirección> soft in` responde de la misma forma, y agrega: `**clear bgp**` **por sí solo tampoco lo resolvería**, porque quien sostiene la sesión es justamente el enrutamiento que está callado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

El veredicto de estos dos no incluye la dirección del vecino, que va en la línea de abajo, para que la primera línea quepa en la pantalla también con IPv6.


:::warning
Una tabla vacía en un equipo así es el plano de control de **su** equipo fuera de servicio, y no el vecino sin enviar rutas. Empiece por `systemctl status frr` y por su journal.

:::

# Próximo paso

* [BGP: clear y mantenimiento sin tirar el tráfico](/s/wiki-es/doc/bgp-clear-y-mantenimiento-sin-tirar-el-trafico-e3Ib6GBYaU)
