# commit y sus variantes

Esta página lista todas las formas del `commit` y dice cuándo usar cada una. Forma parte de [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3).


:::info
**En pocas palabras:** `commit` aplica. `commit check` solo verifica. `commit confirmed` aplica y deshace solo si usted no confirma: úselo al hacer cambios en remoto. `remap`, `cutoff` y `diverge` son palabras que usted tiene que decir para que pasen cambios peligrosos. `commit at` agenda.

:::

# Ejemplo: un cambio remoto seguro

```
prisma# [edit] commit check
prisma# [edit] commit confirmed 5 comment "teste"
prisma# [edit] commit
```


1. `commit check` verifica la candidata sin tocar el equipo.
2. `commit confirmed 5 comment "teste"` aplica, graba el comentario `teste` con la revisión y arma un deshacer automático en 5 minutos.
3. Usted comprueba que todavía alcanza el equipo y escribe `commit`, que confirma. Sin eso, el equipo vuelve solo a lo que estaba.

# Todas las variantes

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `commit` |           | aplica la candidata |
| `commit check` |           | valida sin aplicar |
| `commit remap` |           | aplica un cambio que mueve suscriptores existentes a nuevas direcciones públicas y bloques |
| `commit cutoff` |           | aplica un cambio que deja de anunciar el prefijo por donde llegó esta sesión |
| `commit diverge` |           | aplica un cambio que mapea suscriptores de forma distinta al par con el que este equipo comparte una dirección de servicio |
| `commit confirmed [<1-60>]` | minutos; sin número, 10 | aplica, y deshace solo a menos que se confirme |
| `commit at <cuándo>` | `03:00`, `amanhã`/`tomorrow 03:00`, día de la semana, `AAAA-MM-DD HH:MM` o `in <n> minutes\|hours` | el propio equipo aplica la candidata en ese momento; no se aplica nada ahora |
| `commit comment <texto>` | texto libre; se quitan las comillas que lo rodean | registra una nota junto con este commit, que `show rollback` muestra al lado de la revisión |

`commit` funciona en cualquier nivel del modo de configuración —dentro de `nat`, de `cgnat`, de un pool, de una cuenta, de un bloque de enrutamiento— y después de él usted sigue en el nivel en que estaba. En el modo operacional se rechaza: entre con `configure` antes.

# Cómo se combinan las palabras

* `remap`, `cutoff` y `diverge` se combinan entre sí, en cualquier orden, y van **antes** de `confirmed` o de `comment`. Ejemplos que funcionan: `commit remap comment "ampliação do pool residencial"` y `commit cutoff remap confirmed 5`.
* Cada una reconoce solo la consecuencia que nombra: `diverge` no deja pasar un corte que pedía `cutoff`.
* `confirmed` y `comment` van juntos, en ese orden.
* `commit check` va solo: es una pregunta, no aplica nada, y lo que venga después de `check` no cambia la respuesta.

| Escrito | Qué hace el equipo |
|---------|--------------------|
| `commit confirmed 5 comment "teste"` | ventana de 5 minutos, y el comentario `teste` grabado con la revisión |
| `commit comment teste confirmed 5` | rechazo: `'confirmed' comes first` — no se aplica nada |
| `commit comment "teste confirmed 5"` | graba el comentario `teste confirmed 5`, sin ventana: entre comillas es texto |

El rechazo de la segunda línea existe porque quien escribe eso espera un deshacer automático. Antes, grababa todo como comentario y no abría ninguna ventana.

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [commit check: verificar antes de aplicar](/s/wiki-es/doc/commit-check-verificar-antes-de-aplicar-QvYngI3z11) | Qué verifica el `check`, qué advierte y qué no garantiza |
| [commit remap y commit diverge: cambios que mueven suscriptores](/s/wiki-es/doc/commit-remap-y-commit-diverge-cambios-que-mueven-suscriptores-XtodAw4yMh) | Por qué el `commit` rechaza remapear suscriptores, y la verificación con el par de HA |
| [commit cutoff: el prefijo que lleva su sesión](/s/wiki-es/doc/commit-cutoff-el-prefijo-que-lleva-su-sesion-p5i8Yr4PEp) | El bloqueo contra retirar el anuncio por donde usted mismo llegó |
| [commit confirmed: la red de seguridad para cambios en remoto](/s/wiki-es/doc/commit-confirmed-la-red-de-seguridad-para-cambios-en-remoto-d2uu2FnN0Q) | La ventana que deshace sola, cómo confirmar, reinicio dentro de la ventana |
| [commit at y system reboot at: agendar](/s/wiki-es/doc/commit-at-y-system-reboot-at-agendar-bcK3dj0cwg) | Cómo dejar que el equipo aplique o reinicie a una hora |

# Ver también

* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — la página que reúne este tema
* [Lo que el commit rechaza, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) — cada rechazo y la salida
