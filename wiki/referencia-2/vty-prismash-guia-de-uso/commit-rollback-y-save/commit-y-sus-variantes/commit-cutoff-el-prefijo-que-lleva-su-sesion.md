# commit cutoff: el prefijo que lleva su sesión

Esta página explica el bloqueo que le impide dejar de anunciar sin querer el prefijo por donde su propia sesión llegó al equipo.


:::info
**En pocas palabras:** si el cambio deja de anunciar el prefijo de su sesión, el `commit` pide la palabra `cutoff`. Incluso con ella, el cambio entra como `commit confirmed 10`: si usted pierde el acceso, el equipo vuelve atrás solo.

:::

# Cuándo aparece el bloqueo

Retirar un prefijo a propósito es rutina —un drenaje de mantenimiento, un cliente que se fue—, y el equipo no lo distingue de un error de política. Entonces no rechaza para siempre: pide el nombre. Son dos formas, según lo que hace el cambio.

**El equipo deja de originar el prefijo:**

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

**La política de salida le niega el prefijo a todos los vecinos:**

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

Si es eso lo que usted quiere, escriba `commit cutoff`.

# Cuándo se calla

El bloqueo **se calla** cuando no puede estar seguro:

* cuando este equipo hoy no origina un prefijo que cubra la dirección;
* cuando nada lo anunciaría de todos modos;
* cuando la política de salida de algún vecino no se puede leer hasta el final;
* cuando hay `redistribute` y `aggregate-address` de por medio.

En una sesión de consola serie no hay dirección contra la cual comparar, y el equipo lo dice en lugar de dejarle creer que la verificación se ejecutó.

# `cutoff` no es licencia para quedarse afuera

`commit cutoff` se aplica como `commit confirmed 10`. Si usted pierde el acceso, nadie confirma y el equipo deshace solo. Vea [commit confirmed](/s/wiki-es/doc/commit-confirmed-la-red-de-seguridad-para-cambios-en-remoto-d2uu2FnN0Q).

# Próximo paso

* [commit confirmed: la red de seguridad para cambios en remoto](/s/wiki-es/doc/commit-confirmed-la-red-de-seguridad-para-cambios-en-remoto-d2uu2FnN0Q)
