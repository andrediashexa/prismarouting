# Log de eventos: leerlo en el propio equipo

Esta página muestra cómo leer el registro de eventos en la VTY, con filtros, y cómo seguirlo en vivo. Cualquier cuenta puede leerlo.

# Leer lo que ya pasó: `show log`

Sin filtro, el comando muestra los últimos 50 eventos, el más nuevo al final:

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log severity warning
prisma> show log source routing
prisma> show log kind bgp since 1d
prisma> show log since 1d source vty | match rollback
```

| Filtro | Qué hace |
|--------|----------|
| `last <n>` | los últimos n eventos |
| `since` | desde cuándo. Acepta `45s`, `30m`, `1h`, `2d`, `1w` o una fecha ISO (`2026-10-05`, `2026-10-05T14:00`) |
| `severity` | ese nivel y los más graves |
| `source` | solo un origen (`vty`, `api`, `host`, `dataplane`, `routing`) |
| `kind` | solo un tipo de evento (`bgp`, `link`, `login`...) |

Los filtros se combinan. La hora sale en la zona horaria del equipo.

Una línea más ancha que la consola se dobla, con la continuación con sangría. La primera línea lleva la hora, el nivel, el origen y el comienzo de la frase.

# Seguir en vivo: `monitor log`

Use `monitor log`, con los mismos filtros. Sigue hasta que usted presione Ctrl-C:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind link last 5
prisma> monitor log source routing seconds 300
```

* `severity`, `source` y `kind` eligen qué se sigue.
* `last` y `since` eligen qué se muestra antes. Sin ninguno de los dos, empieza ahora.
* `seconds <n>` se detiene solo después de n segundos.


:::info
`**show logging**`**, sin el** `**log**`**, es otra cosa:** muestra la configuración de log de cada daemon del FRR.

:::

# Próximo paso

[Log de eventos: enviarlo al syslog del NOC](/s/wiki-es/doc/log-de-eventos-enviarlo-al-syslog-del-noc-ag6RdRO8ja)
