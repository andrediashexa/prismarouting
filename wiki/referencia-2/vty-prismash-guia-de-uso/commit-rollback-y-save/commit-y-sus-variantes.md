# commit y sus variantes

`commit`, `commit check`, `commit confirmed` y los demás. Esta página forma parte de [commit, rollback y save](/s/wiki/doc/commit-rollback-y-save-6sAWJkXNO3).

## `commit` y sus variantes

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `commit` |           | aplica la candidata |
| `commit check` |           | valida sin aplicar |
| `commit remap` |           | aplica un cambio que mueve suscriptores existentes a nuevas direcciones públicas y bloques |
| `commit cutoff` |           | aplica un cambio que deja de anunciar el prefijo por donde llegó esta sesión |
| `commit diverge` |           | aplica un cambio que mapea suscriptores de forma diferente al par con quien este equipo comparte una dirección de servicio |
| `commit confirmed [<1-60>]` | minutos; sin número, 10 | aplica, y se deshace solo a menos que se confirme |
| `commit at <cuándo>` | `03:00`, `tomorrow 03:00`, un día de la semana, `AAAA-MM-DD HH:MM` o `in <n> minutes\|hours` | la propia caja aplica la candidata en ese momento; ahora no se aplica nada |
| `commit comment <texto>` | texto libre; las comillas alrededor se eliminan | registra una nota junto con este commit, que `show rollback` muestra al lado de la revisión |

`commit` funciona en cualquier nivel del modo de configuración — dentro de `nat`, de `cgnat`, de un pool, de una cuenta, de un bloque de enrutamiento — y después de él usted sigue en el nivel en que estaba. En el modo operacional se rechaza: entre con `configure` antes.

**Cómo se combinan las palabras.** `remap`, `cutoff` y `diverge` se combinan entre sí, en cualquier orden, y van **antes** de `confirmed` o de `comment`: `commit remap comment "ampliação do pool residencial"` y `commit cutoff remap confirmed 5` funcionan. Cada una reconoce solo la consecuencia que nombra — `diverge` no deja pasar un corte que pedía `cutoff`. `confirmed` y `comment` van juntos, en ese orden:

| Escrito | Qué hace el equipo |
|---------|--------------------|
| `commit confirmed 5 comment "teste"` | ventana de 5 minutos, y el comentario `teste` grabado con la revisión |
| `commit comment teste confirmed 5` | rechazo: `'confirmed' comes first` — no se aplica nada |
| `commit comment "teste confirmed 5"` | graba el comentario `teste confirmed 5`, sin ventana: entre comillas es texto |

El rechazo de la segunda línea existe porque quien escribe eso espera un deshacer automático; antes se grababa todo como comentario y no se abría ninguna ventana.

### Programar: `commit at` y `system reboot at`

Quien programa un cambio para las 03:00 está durmiendo a las 03:00, y la sesión que lo tecleó ya terminó. Por eso lo cumple la **caja**, no la sesión: la programación es un archivo, y una unidad del sistema lo consulta cada 15 segundos. Salir del VTY no cancela nada.

| Tecleado | Lo que hace la caja |
|----------|---------------------|
| `commit at 03:00` | valida la candidata ahora y la aplica a las 03:00 - hoy si todavía no pasó, si no mañana |
| `commit at tomorrow 03:00` | lo mismo, al día siguiente (también `today`, un día de la semana en inglés o `2026-12-20 03:00`) |
| `system reboot at 04:30` | reinicia la caja en ese momento; las sesiones terminan y vuelve sola |
| `show schedule` | lo que está programado, cuándo y por quién |
| `clear schedule [commit \| reboot]` | cancela uno, o los dos |

La hora es la del reloj de la caja. Se acepta desde 1 minuto hasta 30 días por delante; más allá la caja rechaza, para que una programación olvidada no espere para siempre.

**Un** `**commit at**` **solo se cumple en una caja que no cambió.** Guarda la configuración en vigor contra la que se escribió la candidata. En el momento fijado, si la configuración en vigor es otra, alguien tocó la caja entretanto y aplicar la candidata vieja desharía su trabajo: la caja **rechaza**, registra el motivo en el historial de eventos y borra la programación.

**Una caja apagada en el momento fijado no "recupera el atraso".** Pasados 10 minutos la acción se descarta y el evento lo dice: un reinicio fijado para las 03:00 que encuentra la caja arrancando a las 09:00 es el reinicio que acaba de hacer.

Hay un `commit at` y un `system reboot at` a la vez; programar de nuevo reemplaza el anterior. Toda programación, ejecución, rechazo y cancelación va al historial de eventos.

`commit check` va solo: es una pregunta, no aplica nada, y lo que venga después de `check` no cambia la respuesta.

### `commit check` antes que nada

Es el comando que responde *"¿esto pasa la validación?"* antes de aplicar. Revisa la candidata completa sin tocar el equipo — solo comandos de lectura van al dataplane.

**Dice quién sería re-mapeado**, que es la razón de ser de preguntar antes:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

La cuenta no es una estimación: la hace el dataplane, con las dos definiciones y la misma aritmética que ejecutaría después. No es un rechazo — el `check` no aplicó nada, así que no hay nada que rechazar; es la advertencia que el comando existe para dar. Quien rechaza es el `commit` común, descrito en `*commit remap*`, más abajo.

Un cambio que no mueve a nadie no imprime nada de esto. Una advertencia que aparece siempre es una advertencia que nadie lee.

### `commit diverge`, cuando el equipo forma par con otro

En un equipo que **sostiene una dirección de servicio con un par** — es decir, que tiene `vrrp` en una interfaz — el `commit` compara la candidata con la configuración del par, la que usted copió a `/etc/prisma-routing/peer.conf`, y **rechaza** un cambio que haría que los dos mapearan suscriptores de formas diferentes:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Por qué esto es un rechazo y no una advertencia.** En modo determinístico el mapeo es función de la configuración: dos equipos con el mismo pool coinciden sin intercambiar un byte, y dos equipos con pools diferentes **fallan en silencio** — el failover pasa a mapear suscriptores a bloques que el otro equipo nunca usó, y ambos registran un día perfectamente normal. No existe síntoma que notar después.

**Por qué existe la palabra que lo pasa por alto.** Dos equipos no hacen commit en el mismo instante. Toda ampliación de capacidad correcta hace divergir el par entre el primer commit y el segundo, así que un rechazo sin salida se dispararía en todo procedimiento correcto — y la salida se volvería "dejar de copiar la configuración del par", que elimina la verificación en lugar de la divergencia. `commit diverge` es usted diciendo que lo sabe, y el commit sigue.

**En un equipo que no forma par, nada de esto ocurre.** Sin `vrrp` en ninguna interfaz, un `peer.conf` ahí es material de comparación y nada más: el equipo **advierte** sobre la diferencia y aplica, como siempre lo hizo. Ningún archivo en `/etc` crea una relación que la configuración no declara.

También dice **lo que no verificó**:

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

La cuenta es de las sentencias que el equipo pasó al enrutamiento sin leerlas. `show configuration` y `show this` muestran **cuáles** son, marcadas con `<- not checked`. El `commit` común no dice nada al respecto, a propósito: pasar sentencias es el caso normal aquí, y una advertencia en cada commit se vuelve una advertencia que nadie lee - incluida la advertencia que importa, la de que el enrutamiento no guardó lo que se aplicó.


:::warning
Cada statement de enrutamiento — prefix-list, route-map, vecinos BGP — es verificado por la gramática del propio enrutamiento **en el momento en que se escribe**, dentro del bloque en el que usted está: un statement que el enrutamiento no acepta se rechaza ahí mismo, con sus propias palabras, y nada entra en la candidata. Lo que esa verificación no ve es lo que solo tiene sentido frente a la configuración completa — y eso el enrutamiento solo lo decide en el `commit`.

Esto significa que un `commit check` aprobado **no garantiza** que el `commit` siguiente vaya a pasar.

Y los rechazos no son todos iguales. La mayoría se decide **antes** de que se aplique cualquier cosa — el bloqueo de SSH, un route-map que no existe, un pool que el dataplane rechazaría — y en esos no se aplica nada: el equipo queda entero como estaba y la candidata también.

El rechazo por lectura de vuelta es la excepción, y es el que importa aquí. Solo puede decidirse **después** de que el enrutamiento ya recibió la configuración, porque es exactamente el descubrimiento de que la recibió y no la guardó. En ese caso **el resto del commit está vigente** — el CGNAT y la configuración del propio equipo — y la vuelta es `rollback 1`. El propio mensaje lo dice.

Una línea de **route-map** o de **lista** (prefix-list, community-list, as-path) es diferente, y ahí el commit **se revierte solo**. Una línea que el daemon rechazó después de que la verificación de sintaxis la aceptara queda en el texto de la configuración del enrutamiento, palabra por palabra, pero la cláusula se ejecuta sin ella — sin el `set`, o coincidiendo con más de lo que se escribió — en rutas reales. Por eso el `commit` lee lo que cada daemon que aplica el route-map está ejecutando de hecho y, si ninguno ejecuta la línea, rechaza, nombra la línea y restablece el estado anterior. Vale para el route-map que usted escribe y para el que la política compila:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

Un route-map usado al mismo tiempo por un vecino BGP y por una redistribución de OSPF puede tener `set community`: OSPF no ejecuta esa línea, BGP sí, y el commit pasa.

:::

Antes este comando decía solamente *"configuration check succeeds"*, lo que prometía más de lo que había verificado — y en una ventana de mantenimiento es esa frase la que decide si la persona sigue adelante.

### `commit remap` — el seguro contra el desastre silencioso

Un `commit` común **rechaza** cambios que alteren el mapeo de suscriptores existentes. Deben pedirse por su nombre, con `commit remap`.

El motivo es que este es el peor tipo de falla posible en este equipo: agregar un prefijo público tira **toda** la base de suscriptores al mismo tiempo, y la máquina no reporta nada anormal — porque, desde su punto de vista, no ocurrió nada anormal. El rechazo transforma un accidente silencioso en una decisión explícita.

**Es en este rechazo donde aparecen los números.** El dataplane sostiene las dos definiciones y ejecuta la misma aritmética que ejecutaría después, así que la cuenta es exacta y no una estimación — y viene con dos suscriptores de ejemplo, de dónde a dónde:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Registre ese primer número en el ticket de cambio: es cuántos clientes van a llamar.

### `commit cutoff` — el mismo seguro para el prefijo que lleva su sesión

El otro cambio que el equipo no aplica sin oír la palabra: el que deja de anunciar el prefijo por donde llegó **su propia sesión**. Retirar un prefijo a propósito es rutina — un drenaje de mantenimiento, un cliente que se fue —, y el equipo no distingue eso de un error de política. Así que no rechaza para siempre: pide el nombre.

Dos formas, según lo que hace el cambio:

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

**Se calla** cuando no puede estar seguro: cuando este equipo no origina hoy un prefijo que cubra la dirección, cuando nada la anunciaría de todos modos, cuando la política de salida de algún vecino no puede leerse hasta el final, o cuando hay `redistribute` y `aggregate-address` de por medio. En una sesión de consola serial no hay dirección contra la cual verificar, y el equipo lo dice en lugar de dejarle creer que la verificación se ejecutó.

Y `commit cutoff` **no** es una licencia para quedarse afuera: se aplica como `commit confirmed 10` — vea más abajo.

### `commit confirmed` — la red de seguridad para cambios remotos

```
prisma# [edit] commit confirmed 5
```

Aplica ahora, y deshace automáticamente en 5 minutos a menos que usted confirme. Es lo que permite tocar el enrutamiento en una máquina remota: si el cambio corta su propio acceso, la máquina se recupera sola.

Sin número, la ventana es de 10 minutos. El plazo va de 1 a 60; fuera de eso el commit se rechaza y no se aplica nada:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

Cero se rechaza a propósito: sería una ventana que nunca se arma, bajo un `commit complete` que parece haber salido bien.

El equipo responde diciendo dónde está armado el deshacer:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

**Quien deshace es la máquina, no su sesión.** El plazo queda grabado en el equipo. Salir de la VTY, perder el SSH, cerrar la consola serial o reiniciar la máquina **no** cancela nada — solo `commit` cancela. Eso es lo que hace útil al comando: la falla contra la que protege es exactamente la que tira la sesión en la que usted está escribiendo.

#### Confirmar

Cualquier `commit` confirma la ventana abierta — el `commit` sin nada más, y también el que ya trae el próximo cambio:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

La excepción es otro `commit confirmed`: no confirma la ventana anterior, abre una nueva, con el plazo nuevo.

Mientras la ventana esté abierta, quien entre a la VTY es advertido en el banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

#### Reinicio dentro de la ventana

* Reinició **después** de confirmar: no se deshace nada. La confirmación se registra en el momento en que usted la da, no al final de la ventana.
* Reinició **antes** del plazo: el plazo sigue vigente, y es un horario — no un conteo que vuelve a empezar. Un equipo que estuvo apagado más allá de su propio plazo vuelve y deshace de inmediato, porque nadie confirmó.


:::warning
La máquina no distingue "reinicié porque el cambio salió mal" de "reinicié en medio del mantenimiento". En los dos casos deshace. Es el lado seguro: confirmar cuesta una palabra, y recuperar un equipo inalcanzable no cuesta ninguna palabra — cuesta un viaje.

:::

#### Los cambios que se vuelven `commit confirmed` solos

Tres casos se vuelven `commit confirmed 10` **aunque usted no lo pida**: cualquier cambio en `ssh`, cualquier cambio en `user`, y el `commit cutoff` que usted acaba de escribir. Los tres pueden cortar la sesión en la que usted está escribiendo, y el equipo dice por qué:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

Son **tres**, y no cuatro. Entregar al dataplane la placa por donde se alcanza el equipo ya fue el cuarto caso, con una ventana de treinta minutos y un `commit` de confirmación después del reinicio. Dejó de serlo: el equipo reclama su propia placa al iniciar, y el estado que producía aquel deshacer — el ajuste vacío, en un equipo de una sola placa — es exactamente el estado que reclama esa placa. Quien confirmaba y quien no hacía nada terminaban en el mismo lugar, y el segundo pagaba un reinicio para llegar ahí.


:::warning
**Si usted tiene un procedimiento escrito que dice "reinicie, vuelva a entrar y escriba** `**commit**` **para mantener la placa", borre ese paso.** No existe ventana que confirmar. El `commit` es inofensivo y no hace nada, y ningún deshacer reinicia el equipo. `commit confirmed <minutos>` sigue igual para cualquier cambio en el que usted quiera una ventana.

:::

#### Cuando la promesa no puede cumplirse

Si el equipo no logra grabar el plazo — disco lleno, permiso denegado en `/etc/prisma-routing` —, **no** finge:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

En ese estado el deshacer vale solo mientras dure la sesión. Abra una segunda sesión antes de hacer cambios.

# Ver también

* [commit, rollback y save](/s/wiki/doc/commit-rollback-y-save-6sAWJkXNO3) — la página que reúne este tema
