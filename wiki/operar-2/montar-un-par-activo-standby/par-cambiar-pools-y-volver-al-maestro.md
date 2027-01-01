# Par: cambiar pools y volver al maestro

Esta página explica dos cosas del día a día del par: cómo cambiar un pool sin que los equipos queden divergentes, y qué pasa cuando el equipo principal vuelve después de una falla.

# 8. Cambios de pool en un par: `commit diverge`

En un equipo con `vrrp` y con un `peer.conf` legible, el `commit` **rechaza** un cambio que haría que los dos mapeen suscriptores de formas diferentes, y dice qué pool diverge:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
```

El rechazo termina con `if that is what you mean, type: commit diverge`. Como los dos equipos no reciben el `commit` en el mismo instante, toda ampliación correcta pasa por ese momento. El procedimiento:


1. En el primer equipo, haga el cambio y confirme con `commit diverge`.
2. En el segundo, haga el mismo cambio. Con el `peer.conf` antiguo, también puede rechazarlo; use `commit diverge` de nuevo.
3. Ejecute `save` en los dos y copie los dos archivos de nuevo (vea [la copia del peer.conf](/s/wiki-es/doc/par-commit-save-y-la-copia-del-peerconf-Aun8heogeb)).
4. `show cgnat ha` en los dos debe volver a decir que mapean igual.

`commit check` muestra el mismo rechazo, para que usted decida antes de escribir el `commit`. En un equipo sin `vrrp`, nada de esto es un rechazo: un `peer.conf` ahí solo genera un aviso.

El rechazo no ve que el otro equipo cambie después de la copia: solo ve el archivo. Por eso la fecha en `show cgnat ha`.

# 9. `preempt`: quien vuelve, retoma

`preempt` está siempre activo. Cuando el equipo A vuelve (reiniciado, con el cable reconectado, con la prioridad restaurada), **retoma** la dirección de servicio. El par termina donde dice la configuración, y no donde lo dejó la última falla.


:::warning
**La vuelta es una segunda conmutación.** Las conexiones en curso se caen de nuevo cuando el equipo A retoma la dirección.

:::

Para sacar de servicio el equipo activo sin apagarlo, baje su prioridad, como se describe en [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY).

# Próximo paso

[Par: probar la conmutación](/s/wiki-es/doc/par-probar-la-conmutacion-z7vEaEZqi6)
