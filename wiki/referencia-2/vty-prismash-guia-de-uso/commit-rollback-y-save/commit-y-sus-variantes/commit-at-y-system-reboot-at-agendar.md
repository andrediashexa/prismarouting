# commit at y system reboot at: agendar

Esta página muestra cómo dejar que el equipo aplique un cambio o reinicie a una hora fijada, por ejemplo a las 03:00, sin nadie despierto.


:::info
**En pocas palabras:** `commit at 03:00` valida ahora y aplica a las 03:00. Quien lo cumple es el **equipo**: salir de la VTY no cancela. Si alguien toca la configuración antes de la hora, el equipo se niega a aplicar la candidata vieja.

:::

# Ejemplo

```
prisma# [edit] commit at 03:00
prisma# [edit] show schedule
```


1. `commit at 03:00` valida la candidata ahora y la aplica a las 03:00: hoy, si todavía no pasó; si no, mañana.
2. `show schedule` muestra lo que está agendado, cuándo y por quién.

# Los comandos

| Escrito | Qué hace el equipo |
|---------|--------------------|
| `commit at 03:00` | valida la candidata ahora y la aplica a las 03:00: hoy, si todavía no pasó; si no, mañana |
| `commit at tomorrow 03:00` | lo mismo, al día siguiente (también `today`, un día de la semana en inglés o `2026-12-20 03:00`) |
| `system reboot at 04:30` | reinicia el equipo en ese momento; las sesiones terminan y vuelve solo |
| `show schedule` | lo que está agendado, cuándo y por quién |
| `clear schedule [commit \| reboot]` | cancela el agendamiento, o los dos |

# Cómo funciona

Quien agenda un cambio para las 03:00 está durmiendo a las 03:00, y la sesión que escribió el comando ya terminó. Por eso quien lo cumple es el **equipo**, no la sesión: el agendamiento es un archivo, y una unidad del sistema lo consulta cada 15 segundos. Salir de la VTY no cancela nada.

* La hora es la del reloj del equipo.
* Se acepta de 1 minuto a 30 días hacia adelante. Más allá, el equipo rechaza, para que un agendamiento olvidado no quede para siempre.
* Hay un `commit at` y un `system reboot at` a la vez. Agendar de nuevo reemplaza el anterior.
* Todo agendamiento, cumplimiento, rechazo y cancelación va al historial de eventos.

# Cuando el agendamiento no se cumple

**Un** `**commit at**` **solo se cumple en un equipo que no cambió.** Guarda la configuración en vigor contra la que se escribió la candidata. En el momento fijado, si la configuración en vigor ya es otra, alguien tocó el equipo en el intervalo, y aplicar la candidata vieja desharía el trabajo de esa persona. El equipo **rechaza**, registra el motivo en el historial de eventos y borra el agendamiento.

**Un equipo apagado en el momento fijado no "recupera el atraso".** Pasados 10 minutos de la hora, la acción se descarta y el evento lo dice. Un reinicio fijado para las 03:00 que encuentra al equipo arrancando a las 09:00 es el reinicio que acaba de hacer.

# Cómo saber si salió bien

Antes de la hora, `show schedule` muestra el agendamiento. Después, el historial de eventos registra si se cumplió, se rechazó o se descartó.

# Ver también

* [commit y sus variantes](/s/wiki-es/doc/commit-y-sus-variantes-g3gL92zPl9) — la página que reúne este tema
