# BGP: lo que se rechaza antes del enrutamiento

Esta página lista lo que el equipo rechaza en BGP antes de enviarlo al enrutamiento. Son rechazos de **forma**, no de funcionamiento: si el vecino va a responder no está en la configuración, y el equipo no finge saberlo. Todos evitan lo mismo: una sesión que parece correcta y queda muda.


:::info
**En pocas palabras:** sin `remote-as`, sin peer group declarado, con una interfaz que no existe o una route-map que no existe, el equipo rechaza y dice qué falta. Un `call` a una route-map inexistente es solo un aviso, porque no es peligroso.

:::

# Un ejemplo

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

El motivo viene primero; la sentencia rechazada viene en la última línea, completa. El mensaje nombra la route-map que falta y da las dos salidas: definir la política, o escribir la cláusula que deja pasar todo.

# Los rechazos de forma

| Lo que usted escribió | Por qué lo rechaza el equipo |
|-----------------------|------------------------------|
| Un vecino sin `remote-as` | FRR rechaza cualquier otra sentencia de él. En una sesión sin dirección, FRR la acepta y deja el vecino detenido en Idle con AS 0 para siempre, que es peor; por eso el rechazo vale para las dos formas. |
| Una sesión sin dirección apuntada a una interfaz que el equipo no tiene | FRR la acepta, el vecino queda en Idle y no se dice nada más sobre él. |
| Un peer group que nadie declaró | `neighbor X peer-group IX` sin el `neighbor IX peer-group` que crea el grupo. |
| Un miembro cuyo grupo tampoco tiene AS | El miembro hereda el AS del grupo, así que un vecino sin AS propio es correcto cuando el grupo tiene uno. Lo que no puede pasar es que ninguno de los dos lo tenga. |
| `update-source` apuntando a una interfaz que el equipo no tiene | FRR lo acepta, la sesión sale de ningún lugar y nunca se establece, y la configuración sigue leyéndose bien. |

# Una route-map citada y nunca definida

Este es el rechazo que evita la **sesión silenciosa**. El enrutamiento acepta apuntar un vecino a una route-map que no existe: la sesión se establece, queda Established, y no transporta ninguna ruta. Tres semanas después, `show bgp summary` muestra una sesión activa con cero prefijos, y la configuración sigue leyéndose perfectamente bien: la política está allí, escrita, apuntando a la nada.

El rechazo vale para las tres formas que se midieron negando todo:

* `neighbor <dirección> route-map`
* `redistribute ... route-map`
* `network <prefijo> route-map`

## Lo que es solo un aviso


:::info
`call` a una route-map inexistente **no** se rechaza, y la diferencia se midió, no se dedujo: el enrutamiento salta una llamada que no resuelve y la cláusula sigue adelante, así que el prefijo se sigue anunciando. Es una línea muerta, no una línea peligrosa:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

Lo contrario, una route-map definida que nadie usa, también es solo un aviso. La configuración muerta es desorden, no peligro, y es exactamente lo que queda en el equipo entre dos commits de quien arma primero la política.

:::

## En un equipo que ya tiene la referencia


:::info
En un equipo que **ya está** en ese estado, la sentencia sale como aviso y el commit pasa. Es a propósito: la misma verificación se ejecuta cuando el equipo carga la configuración guardada en el arranque, y allí rechazaría el archivo **completo**; un equipo cuya configuración guardada tiene la referencia arrancaría sin nada. El equipo rechaza el commit que **introduce** la referencia; en el equipo que ya la tiene se puede seguir trabajando.

:::

# Ver también

* [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD): la página que reúne este tema
* [BGP: peer groups y rangos de escucha](/s/wiki-es/doc/bgp-peer-groups-y-rangos-de-escucha-MZxpTPjyni): los rechazos de los rangos de escucha y del `no neighbor`
