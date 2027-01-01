# commit confirmed: la red de seguridad para cambios en remoto

Esta página explica el `commit confirmed`: aplica ahora y deshace solo si usted no confirma. Es lo que permite tocar enrutamiento, SSH o cuentas en un equipo remoto sin riesgo de perderlo.


:::info
**En pocas palabras:** `commit confirmed 5` aplica y arma un deshacer en 5 minutos. Si el cambio corta su acceso, el equipo vuelve atrás solo. Si salió bien, escriba `commit` para confirmar. Quien deshace es el equipo, no su sesión: salir o reiniciar no cancela.

:::

# Ejemplo completo

```
prisma# [edit] commit confirmed 5
```

El equipo aplica y responde diciendo dónde quedó armado el deshacer:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

Usted comprueba que todavía alcanza el equipo y confirma:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

# El plazo

* Sin número, la ventana es de 10 minutos.
* El plazo va de 1 a 60 minutos. Fuera de eso el commit se rechaza y no se aplica nada:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

El cero se rechaza a propósito: sería una ventana que nunca se arma, bajo un `commit complete` que parece haber salido bien.

# Quien deshace es la máquina, no su sesión

El plazo queda grabado en el equipo. Salir de la VTY, perder el SSH, cerrar la consola serie o reiniciar la máquina **no** cancela nada: solo `commit` cancela. Eso es lo que hace útil al comando: la falla contra la que protege es justamente la que tumba la sesión en la que usted está escribiendo.

# Confirmar

* Cualquier `commit` confirma la ventana abierta: el `commit` solo, y también el que ya trae el próximo cambio.
* La excepción es otro `commit confirmed`: no confirma la ventana anterior, abre una nueva, con el plazo nuevo.

Mientras la ventana esté abierta, quien entre en la VTY recibe el aviso en el banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

# Reinicio dentro de la ventana

* Reinició **después** de confirmar: no se deshace nada. La confirmación se registra en el momento en que usted la da, no al final de la ventana.
* Reinició **antes** del plazo: el plazo sigue valiendo, y es una hora fija, no una cuenta que vuelve a empezar. Un equipo que estuvo apagado más allá de su plazo vuelve y deshace en el acto, porque nadie confirmó.


:::warning
La máquina no distingue "reinicié porque el cambio salió mal" de "reinicié en medio del mantenimiento". En los dos casos deshace. Es el lado seguro: confirmar cuesta una palabra, y recuperar un equipo inalcanzable no cuesta ninguna palabra: cuesta un viaje.

:::

No ejecute `save` dentro de la ventana: confirme primero y guarde después (vea [save: grabar para sobrevivir al reinicio](/s/wiki-es/doc/save-grabar-para-sobrevivir-al-reinicio-5CVDU4nykX)).

# Los cambios que se vuelven `commit confirmed` solos

Tres casos se vuelven `commit confirmed 10` **aunque usted no lo pida**:

* cualquier cambio en `ssh`;
* cualquier cambio en `user`;
* el `commit cutoff` que usted acaba de escribir.

Los tres pueden cortar la sesión en la que usted está escribiendo, y el equipo dice por qué:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

Son **tres**, y no cuatro. Entregar al dataplane la placa por donde se alcanza el equipo fue el cuarto caso, con una ventana de treinta minutos y un `commit` de confirmación después del reinicio. Dejó de serlo: el equipo reclama su propia placa al iniciar, y el estado que producía aquel deshacer —el ajuste vacío, en un equipo de una sola placa— es exactamente el estado que reclama esa placa. Quien confirmaba y quien no hacía nada terminaban en el mismo lugar, y el segundo pagaba un reinicio para llegar ahí.


:::warning
**Si usted tiene un procedimiento escrito que dice "reinicie, entre de nuevo y escriba** `**commit**` **para mantener la placa", borre ese paso.** No hay ninguna ventana que confirmar. El `commit` es inofensivo y no hace nada, y ningún deshacer reinicia el equipo. `commit confirmed <minutos>` sigue igual para cualquier cambio en el que usted quiera una ventana.

:::

# Cuando la promesa no se puede hacer

Si el equipo no logra grabar el plazo —disco lleno, permiso denegado en `/etc/prisma-routing`—, **no** finge:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

En ese estado el deshacer vale solo mientras dure la sesión. Abra una segunda sesión antes de hacer cambios.

# Cómo saber si salió bien

Después de confirmar, el equipo responde `confirmed: the box will not roll this change back`, y el banner de quien entra en la VTY ya no muestra el aviso de `commit confirmed` pendiente.

# Próximo paso

* [commit at y system reboot at: agendar](/s/wiki-es/doc/commit-at-y-system-reboot-at-agendar-bcK3dj0cwg)
