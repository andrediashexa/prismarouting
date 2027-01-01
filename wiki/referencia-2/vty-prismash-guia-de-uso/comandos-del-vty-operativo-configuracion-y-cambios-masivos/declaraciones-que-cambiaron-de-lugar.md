# Declaraciones que cambiaron de lugar

Algunas declaraciones cambiaron de lugar en la jerarquía, para quedar donde el operador las busca. Esta página dice adónde fue cada una y qué pasa con la forma antigua, escrita o en un archivo guardado.


:::warning
**La forma de una sola línea del CGNAT (**`**nat cgnat pool ...**`**,** `**cgnat ...**`**) se rechaza, ya sea escrita o leída de un archivo guardado.** Después de actualizar, ejecute `save` antes de reiniciar.

:::

# Adónde fue cada una

| Antes | Ahora |
|-------|-------|
| CGNAT en una sola línea | los niveles `nat` > `cgnat`, en los que se entra (`nat`, `cgnat`, `pool residencial`) |
| rutas estáticas | un bloque debajo de `router`: `router static`, con `<prefijo> next-hop <siguiente-salto>` adentro |
| la placa del dataplane | `system` > `dataplane` |
| el lado del CGNAT de una interfaz | en su bloque: `cgnat inside` o `cgnat outside` |
| pool NAT64 | `nat` > `nat64`, al lado de `cgnat` |
| `mode dynamic` | `mode bpa` |
| `radius` dentro de `pppoe` | `aaa` > `radius` |

# Qué pasa con la forma antigua

| Forma antigua | Escrita | En un archivo guardado |
|---------------|---------|------------------------|
| `nat cgnat pool ...`, `cgnat ...` en una línea | rechazada | rechazada              |
| `dataplane interface` en la raíz | rechazada, indicando adónde se movió | todavía se lee; el próximo `save` la reescribe |
| `route ...` dentro de `router static` | retirada: la única forma es `<prefijo> next-hop ...` | el archivo se rechaza **completo** |
| pool NAT64 dentro de `cgnat` | rechazado, sin cambio automático | rechazado, sin cambio automático |
| `mode dynamic` | rechazado, con la palabra nueva | se lee y se vuelve a grabar con `mode bpa` |
| `radius` dentro de `pppoe` | rechazado, indicando adónde se movió | se lee y se vuelve a grabar en la forma nueva |

Dos formas antiguas siguen valiendo:

* `interface <nombre> inside` dentro de `cgnat` todavía se acepta, con una nota que indica que aparecerá en el bloque de la interfaz.
* `ip route ...` en la raíz sigue yendo al enrutamiento.

# Ver también

* [Comandos del modo de configuración](/s/wiki-es/doc/comandos-del-modo-de-configuracion-TgWovFjAVy)
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3)
