# Qué pasa en el arranque

Esta página explica cómo el equipo aplica el archivo guardado cuando enciende, qué hace que rechace el archivo completo y qué tolera. Léala antes de actualizar o reiniciar un equipo.


:::info
**En pocas palabras:** en el arranque, una línea que la VTY no entiende hace que el equipo **rechace el archivo completo**. Se toleran tres casos: una placa que desapareció, un `block-stride` sin efecto y palabras antiguas que cambiaron de nombre.

:::

# Cómo se carga el archivo

`prisma-routing.service` ejecuta `prismash --load /etc/prisma-routing/prisma-routing.conf` después de que el VPP (el dataplane) acepta comandos.

`--load` **rechaza el archivo completo** si hay una línea que la VTY no logra interpretar, en lugar de aplicar el resto. Es deliberado. Corriendo sin nadie mirando, aplicar un archivo *menos una línea* dejaría distintas la configuración en disco y la que está en ejecución, y alguien lo descubriría leyendo las dos mucho después.

# Lo que `--load` no rechaza, y por qué

| Caso | Qué hace el equipo |
|------|--------------------|
| **Una placa que el equipo no tiene** | lo que depende de ella queda esperando, el resto levanta, y `show configuration pending` lista lo que quedó fuera (vea `this box has no interface <nombre>` en [Qué rechaza commit, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7)) |
| **El** `**block-stride**` **de un pool** `**deterministic**`, que nunca tuvo efecto ahí | el pool levanta como ya corría, y el log del arranque dice `note: block-stride <n> dropped from pool <nombre>`; hasta el próximo `save`, el archivo en disco y la configuración en ejecución difieren en esa línea. El rechazo `block-stride applies to bpa pools only` explica por qué |
| **Palabras antiguas que cambiaron de nombre** | `mode dynamic` se lee como `mode bpa`, con la nota `note: 'mode dynamic' is now 'mode bpa' in pool <nombre>`, y `radius` dentro de `pppoe` se lee como `aaa` > `radius`; el archivo se vuelve a grabar con la forma nueva |

Un pool NAT64 escrito dentro de `cgnat`, en cambio, se rechaza: va en `nat` > `nat64`, y el cambio no es automático.

# Cómo aparece el rechazo

El rechazo se lee en el arranque, en una consola de 80 columnas, así que se parte en trozos que caben. La ruta del archivo y la línea rechazada salen **completas**, cada una en su propia línea, para que usted pueda copiarlas y buscarlas. El motivo viene en texto corrido debajo.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

El mismo formato vale cuando el deshacer automático de un `commit confirmed` encuentra una línea así en lo que iba a restaurar, y cuando `rollback` no puede leer una revisión.


:::warning
**Antes de reiniciar un equipo recién actualizado, ejecute** `**save**`**.** Las formas antiguas que la versión nueva ya no acepta (como la forma de una sola línea del CGNAT) hacen que el arranque rechace el archivo completo. `save` reescribe el archivo en la forma nueva.

:::

# Ver también

* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — la visión general
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — el orden de arranque que aplica lo que se guardó
