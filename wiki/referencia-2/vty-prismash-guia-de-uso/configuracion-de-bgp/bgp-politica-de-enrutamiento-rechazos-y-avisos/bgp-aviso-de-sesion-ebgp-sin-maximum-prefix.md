# BGP: aviso de sesión eBGP sin maximum-prefix

Esta página explica el aviso que muestra el `commit` cuando una sesión eBGP no tiene `maximum-prefix`, por qué existe y cuándo no aparece.


:::info
**En pocas palabras:** sin `maximum-prefix`, un vecino que filtra la tabla completa llena el equipo hasta que se acaba la memoria. El equipo **advierte, nunca rechaza**, y advierte una sola vez, para el cambio que creó la situación. Las sesiones iBGP quedan fuera.

:::

# El aviso

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

Para resolverlo, el propio mensaje sugiere la línea: `neighbor 200.150.0.2 maximum-prefix 10000`, que tira la sesión (y no el equipo) por encima de 10.000 prefijos.

# Por qué existe

Un vecino que filtra la tabla completa dentro de un equipo dimensionado para algunos miles de rutas tira el equipo. BGP **no impide nada por defecto**: el enrutamiento acepta cada prefijo que envíe el vecino hasta que se acaba la memoria. `maximum-prefix` es la única sentencia que tira la sesión en lugar del equipo.

# Por qué es solo un aviso

La decisión es de quien opera. Un route server, un cliente cuya tabla se sabe pequeña y un enlace de laboratorio funcionan sin límite a propósito.

# Cuándo aparece el aviso, y cuándo no

* **Avisa una vez.** El aviso sale por los vecinos que **este cambio** pone en ese estado. Un equipo con tres tránsitos deliberadamente sin límite cargaría tres avisos en cada commit por el resto de su vida, y una alarma que está siempre encendida es una alarma que nadie lee.
* **iBGP queda fuera**, por decisión: del otro lado hay un equipo del mismo operador, la tabla es la que este AS ya decidió cargar, y un límite allí se dispara cuando la red crece y no cuando alguien filtra. Vale para `remote-as` igual al AS de la propia estrofa y para `remote-as internal`.
* **En el peer group, cubre a todos los miembros.** Un `maximum-prefix` en el grupo es donde quien tiene seis tránsitos pone el límite una sola vez.
* `maximum-prefix-out` **no cubre**: esa sentencia limita lo que **este** equipo anuncia, que es otro tema.
* **En una VRF**, el AS local es el del bloque: el mismo AS vecino puede ser eBGP en un bloque e iBGP en otro, y el aviso sigue eso.

# Ver también

* [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD): la página que reúne este tema
* [BGP: comandos del router bgp y del vecino](/s/wiki-es/doc/bgp-comandos-de-router-bgp-y-del-vecino-PR6yT0WY7i): la sintaxis de `maximum-prefix`
