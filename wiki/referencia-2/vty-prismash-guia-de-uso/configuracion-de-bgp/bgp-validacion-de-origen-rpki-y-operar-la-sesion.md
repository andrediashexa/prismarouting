# BGP: validación de origen (RPKI) y operar la sesión

La validación de origen por RPKI, y qué se escribe cuando una sesión está mal. Esta página forma parte de [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx).

# Validación de origen (RPKI)

Un proveedor que valida orígenes en el resto de la red no debería tener, en el borde, un equipo que acepta lo que le digan. El enrutamiento de este equipo habla RTR: se conecta a un validador que usted ya opera y pasa a marcar cada ruta aprendida como `valid`, `invalid` o `notfound`, para que su política decida qué hacer con cada una.

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

La primera cláusula descarta lo que el validador reprueba; la segunda deja pasar todo lo demás. Sin la segunda, la route-map niega todo al final, que es el comportamiento normal de una política, y aquí filtraría la sesión completa en lugar de filtrar solo lo inválido.

## Lo que entiende el bloque `rpki`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `rpki cache tcp` | `<host> <puerto> [source <A.B.C.D>] preference <1-255>` | un validador, por RTR sobre TCP |
| `rpki cache ssh` | `<host> <puerto> <usuario> <clave-privada> [known-hosts] [source <A.B.C.D>] preference <1-255>` | un validador, por RTR sobre SSH |
| `rpki polling_period` | `<1-86400>` | segundos entre actualizaciones |
| `rpki expire_interval` | `<600-172800>` | segundos hasta descartar lo que envió el validador |
| `rpki retry_interval` | `<1-7200>` | segundos hasta volver a intentar con un validador perdido |
| `rpki reset` |           | descarta lo que enviaron los validadores y vuelve a preguntar |

## La palabra del transporte no es opcional

La forma es `rpki cache tcp <host> <puerto> [source <A.B.C.D>] preference <1-255>`, o `rpki cache ssh ...`. Omitir el `tcp` no es un atajo: es un comando desconocido, y el equipo lo rechaza como rechazaría cualquier palabra que no existe.

## Es un módulo, y un módulo que no está cargado no existe

El soporte de RPKI viene en un paquete separado del enrutamiento, `frr-rpki-rtrlib`. El appliance ya lo instala. El síntoma de cuando falta es engañoso y conviene reconocerlo:

```
bgpd is not running
```

Toda palabra de RPKI responde eso, porque el enrutamiento se niega a arrancar cuando se le pide cargar un módulo que no encuentra. La respuesta apunta al lugar equivocado: parece enrutamiento caído, es un módulo ausente. Por eso el autotest de arranque verifica el módulo **por el nombre**, y no por la versión del enrutamiento, que informa soporte de RPKI esté el módulo presente o no.

## Las dos cosas que advierte el `commit`

Escribir la política antes de configurar el cache es un orden de trabajo legítimo, así que ninguna de las dos es un rechazo, pero las dos cambian lo que hace la política, y en silencio.

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

Sin cache, todo es `notfound`, y de eso trata la advertencia: una cláusula en `notfound` coincide con **todas** las rutas del equipo. El otro lado también se advierte, con la frase equivalente: una cláusula en `valid` o `invalid` no coincide con **ninguna**, porque sin validador ninguna ruta llega a ser ni una cosa ni la otra. La misma política, con y sin cache, hace cosas opuestas.

## La falla que esto evita, y la que crea


:::warning
Un validador que se cayó termina marcando **todo** como `notfound`. Una política que niega `invalid` sigue funcionando en ese estado; una política que trata `notfound` como sospechoso pasa a degradar todas las rutas del equipo el día en que el cache quede fuera de servicio, y un cache fuera de servicio es algo ordinario, no una catástrofe.

:::

Esa es la razón por la que la recomendación es negar `invalid` y no desconfiar de `notfound`. La primera falla cerrada para lo que el validador reprueba; la segunda falla cerrada para internet entera.

## Lo que dice el equipo cuando el cache desaparece

Con el cache activo, el resumen de BGP dice así:

```
  RPKI: 1 of 1 cache(s) connected
```

Y cuando desaparece:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

Las dos mitades de esa segunda frase importan. La validación **no** se detiene de inmediato: la tabla de prefijos que ya envió el cache sigue vigente, y solo expira después del `expire_interval` del propio enrutamiento, 7200 segundos por defecto. Decir "nada está validado" lo mandaría a buscar un incidente que todavía no empezó; decir solo "cache fuera de servicio" ocultaría que va a empezar.


:::info
En `show rpki cache-connection`, la línea de encabezado `**Connected to group 1**` sigue allí mientras el cache esté configurado: medido setenta segundos después de que se mató el validador, todavía decía *Connected*. Quien dice la verdad es el marcador `**(connected)**` de cada cache, que desaparece en menos de un segundo. Todo en este producto lee el marcador; al verificar a mano, lea también el marcador.

:::

# Operar la sesión: lo que se escribe cuando algo está mal

## `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

La última línea es la que existe solo aquí. Una sesión Established que transporta 412 prefijos es una respuesta verdadera a **otra** pregunta: quien reenvía es la tabla del dataplane, y un prefijo que el enrutamiento tiene y el dataplane no recibió no mueve ningún paquete. Cuando los dos discrepan:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

El conteo es del total, no por sesión. La tabla de reenvío no guarda por qué sesión llegó la ruta, y poner un número por vecino allí sería poner un número que no se sostiene.

En un hub, las sesiones aceptadas de un rango de escucha aparecen marcadas con `*`, y una línea más las cuenta contra el límite:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

## Rutas que el equipo no está guardando

`show bgp neighbor <dirección> received-routes` muestra lo que envió el vecino **antes** de la política de entrada, y eso el equipo solo lo tiene si se le pidió guardarlo. Sin `soft-reconfiguration inbound` la tabla sale vacía, y "no recibí rutas" y "no las estoy guardando" son respuestas diferentes para mirar durante un incidente:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <dirección> soft in` rechaza por el mismo motivo, y la salida que ofrece es la que siempre funciona: reiniciar la sesión y volver a tomar las rutas.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

Los dos rechazos vienen en líneas dentro del ancho de la consola. Durante un tiempo el veredicto y la primera explicación salían pegados en una sola línea, que medía de 92 a 106 columnas en una pantalla de 79.

Y note que el veredicto **empieza por la dirección**, sin la palabra `neighbour` delante. Se quitó porque la dirección que sigue ya dice de quién se habla, y costaba diez columnas en una línea que el equipo no corta: con un vecino IPv6 en lugar de uno IPv4, el veredicto llegaba a 87 columnas en una pantalla de 79. La dirección del vecino entra en todas las líneas de este rechazo, así que es ella la que manda en el ancho de todas, y por eso la palabra sobrante fue la primera en salir.

## Y cuando quien no responde es el enrutamiento

Son **tres** respuestas y no dos. "El vecino no guarda" es una lectura de la configuración vigente, y en un equipo cuyo enrutamiento no está respondiendo no hay configuración leída: no hay ninguna lectura. Decir allí que falta el `soft-reconfiguration inbound` lo mandaría a agregar una línea que el equipo quizás ya tiene, a un daemon que no está activo para recibirla, y apuntaría a un comando que le pregunta al mismo enrutamiento callado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

`clear bgp <dirección> soft in` responde de la misma forma, y agrega la parte que importa allí: `**clear bgp**` **por sí solo tampoco lo resolvería**, porque quien sostiene la sesión es justamente el enrutamiento que está callado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

El veredicto de estos dos **no incluye la dirección del vecino**, y es deliberado: la dirección va en la línea de abajo. Nadie corta la primera línea, y con un vecino IPv6 en medio llegaría a 99 columnas en una pantalla de 79.

Una tabla vacía en un equipo así es el plano de control de **su** equipo fuera de servicio, y no el vecino sin enviar rutas. Son problemas diferentes y eso es lo que esta tercera respuesta existe para separar.

## `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

Es operacional: no cambia nada en disco. Exige una cuenta de administrador, porque reiniciar una sesión es una caída a propósito.

## Mantenimiento sin tirar el tráfico

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

RFC 8326. Antes de un mantenimiento, el tráfico **se drena** en lugar de caerse: los anuncios salen marcados con la comunidad de graceful shutdown, y las rutas que recibió este equipo pasan a tener preferencia local cero; es decir, deja de ser el camino preferido mientras asume quien tenga otro camino.

`no bgp graceful-shutdown` deshace las dos cosas. Un interruptor de mantenimiento que no vuelve atrás no es un interruptor de mantenimiento.


:::info
Verifique por el efecto, no por el texto: `show bgp <prefijo>` en el vecino debe mostrar la comunidad `gracefulShutdown`, y `show bgp <prefijo>` aquí debe mostrar preferencia local 0. Si la configuración tiene la línea y el vecino no ve la comunidad, la sesión todavía no volvió a anunciar.

:::

# Ver también

* [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx) — la página que reúne este tema
