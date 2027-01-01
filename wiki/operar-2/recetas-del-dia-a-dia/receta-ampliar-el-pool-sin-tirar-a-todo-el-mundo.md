# Receta: ampliar el pool sin tirar a todo el mundo

**Existe un camino que no tira a nadie**, y no es hacer crecer el pool actual. Esta receta muestra ese camino y, cuando no haya opción, cómo ampliar el pool existente en una ventana.

# Por qué no hacer crecer el pool actual

Agregar un prefijo en `prefix-outside` cambia el cálculo del mapeo y mueve a **todos** los suscriptores al mismo tiempo. En cambio, un **segundo pool**, que sirve una porción diferente del espacio de suscriptores, tiene su propio mapeo y no toca el existente.

# El camino sin interrupción: un segundo pool

```
configure
 nat
  cgnat
   pool residencial-2
    prefix-inside 100.64.4.0/22
    prefix-outside 45.170.16.0/26
    block-size 512
    policy interleaved
    mode deterministic
    exit
   exit
  exit
 commit
 exit
save
```

Los suscriptores nuevos se aprovisionan en el rango interno del pool nuevo. Los dos pools conviven indefinidamente, y cada uno tiene su propio registro de auditoría.

# Cuando ampliar el pool existente es inevitable: ventana

```
show configuration compare
commit check                 valida sin tocar el equipo
commit                       rechaza, e imprime cuántos se mueven y adónde
commit remap                 aplica de verdad
```

Los números salen del `commit check`, antes de aplicar, y el `commit` común imprime los mismos al rechazar. No son una estimación: el dataplane ejecuta el mismo cálculo que ejecutaría después, así que el conteo es exacto y viene con dos suscriptores de ejemplo.


:::info
**Registre ese número en el ticket:** es cuántos clientes van a llamar.

:::

El procedimiento completo de los dos caminos, con lo que cambia y lo que no, está en [Ampliar capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX).
