# BGP: validación de origen (RPKI)

Esta página muestra cómo conectar el enrutamiento del equipo a un validador RPKI que usted ya opera, para que cada ruta aprendida quede marcada y su política decida qué hacer con ella. Un proveedor que valida orígenes en el resto de la red no debería tener, en el borde, un equipo que acepta lo que le digan.


:::info
**En pocas palabras:** configure el validador en `rpki` con `rpki cache tcp ...` y, en la política de entrada, niegue `invalid` y deje pasar el resto. No desconfíe de `notfound`: el día en que el validador se caiga, todo pasa a ser `notfound`.

:::

# Cómo se conectan las piezas

Observe en el diagrama que el validador no está en el camino de las rutas: solo entrega la lista que el equipo usa para marcarlas.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V[("Su validador RPKI")]
    T["Tránsito<br/><small>AS 64500</small>"]
    P(["<b>Prisma</b><br/><small>marca cada ruta:<br/>valid, invalid o notfound</small>"])
    M["Su política<br/><small>deny invalid<br/>permit el resto</small>"]
    F["Tabla de rutas"]
    V -. "lista de orígenes<br/>por RTR" .-> P
    T -- "rutas aprendidas" --> P
    P -- "ruta marcada" --> M
    M -- "valid y notfound" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class V,T ext
```

# Un ejemplo comentado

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


1. `rpki cache tcp 10.0.0.10 8282 preference 1`: el validador, por RTR sobre TCP.
2. `route-map RM-TRANSITO-IN deny 5` con `match rpki invalid`: descarta lo que el validador reprueba.
3. `route-map RM-TRANSITO-IN permit 10`: deja pasar todo lo demás.
4. `neighbor ... route-map RM-TRANSITO-IN in`: lo aplica en la entrada del tránsito.


:::warning
No olvide la segunda cláusula (`permit 10`). Sin ella, la route-map niega todo al final, que es el comportamiento normal de una política, y aquí filtraría la sesión completa en lugar de filtrar solo lo inválido.

:::

En `policy-options`, la condición equivalente es `from validation-state` (vea [policy-options: las condiciones from](/s/wiki-es/doc/policy-options-las-condiciones-from-64KfByu9ZO)).

# Lo que entiende el bloque `rpki`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `rpki cache tcp` | `<host> <puerto> [source <A.B.C.D>] preference <1-255>` | Un validador, por RTR sobre TCP. |
| `rpki cache ssh` | `<host> <puerto> <usuario> <clave-privada> [known-hosts] [source <A.B.C.D>] preference <1-255>` | Un validador, por RTR sobre SSH. |
| `rpki polling_period` | `<1-86400>` | Segundos entre actualizaciones. |
| `rpki expire_interval` | `<600-172800>` | Segundos hasta descartar lo que envió el validador. |
| `rpki retry_interval` | `<1-7200>` | Segundos hasta volver a intentar con un validador perdido. |
| `rpki reset` |           | Descarta lo que enviaron los validadores y vuelve a preguntar. |

**La palabra del transporte no es opcional.** La forma es `rpki cache tcp <host> <puerto> [source <A.B.C.D>] preference <1-255>`, o `rpki cache ssh ...`. Omitir el `tcp` no es un atajo: es un comando desconocido, y el equipo lo rechaza como rechazaría cualquier palabra que no existe.

# Las dos cosas que advierte el `commit`

Escribir la política antes de configurar el cache es un orden de trabajo legítimo, así que nada de esto es un rechazo. Pero las dos cosas cambian lo que hace la política, y en silencio:

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

* **Sin cache, todo es** `**notfound**`**.** Una cláusula en `notfound` coincide con **todas** las rutas del equipo.
* **El otro lado también se advierte**, con la frase equivalente: una cláusula en `valid` o `invalid` no coincide con **ninguna**, porque sin validador ninguna ruta llega a ser ni una cosa ni la otra.

La misma política, con y sin cache, hace cosas opuestas.

# Cuando aparece `bgpd is not running`

El soporte de RPKI viene en un paquete separado del enrutamiento, `frr-rpki-rtrlib`. El appliance ya lo instala. El síntoma de cuando falta es engañoso:

```
bgpd is not running
```

Toda palabra de RPKI responde eso, porque el enrutamiento se niega a arrancar cuando se le pide cargar un módulo que no encuentra. Parece enrutamiento caído; es un módulo ausente. Por eso el autotest de arranque verifica el módulo **por el nombre**, y no por la versión del enrutamiento, que informa soporte de RPKI esté el módulo presente o no.

# Próximo paso

* [BGP: cuando el validador RPKI se cae](/s/wiki-es/doc/bgp-cuando-el-validador-rpki-se-cae-fl747iVRi3)
