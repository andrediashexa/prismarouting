# show interface terse y description

Esta página muestra las dos listas cortas de interfaces: `terse`, que separa el estado configurado del estado del cable, y `description`, que dice para qué sirve cada puerto. Úselas cuando algo anda mal y usted necesita saber, de un vistazo, si el puerto cayó o si alguien lo bajó.


:::info
**En pocas palabras:** `Admin` es lo que alguien configuró; `Link` es lo que está haciendo el cable. up/down es el cable, el transceptor o el otro lado. down/down es `shutdown`. Al final, el equipo nombra las interfaces configuradas up con enlace down.

:::

# `show interface terse`: administrativo y enlace, separados

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| Columna | Qué significa |
|---------|---------------|
| `Admin` | El estado que alguien configuró |
| `Link`  | Lo que está haciendo el enlace |
| `Proto` | `inet` para IPv4, `inet6` para IPv6 |
| `Local` | La dirección  |

## Cómo leer `Admin` y `Link`

| `Admin` | `Link` | Qué es |
|-------|------|--------|
| `up`  | `up` | Normal |
| `up`  | `down` | **Es el cable, el transceptor o el otro lado**: la configuración está levantada |
| `down` | `down` | Alguien escribió `shutdown` |

**Por qué dos columnas.** Son dos hechos, y la diferencia entre ellos es el defecto. Una sola columna de "estado" no distingue *alguien aplicó* `shutdown` de *se cortó la fibra*, y esa es justamente la lista que se abre cuando algo anda mal. Por eso el equipo también nombra, al final, las interfaces configuradas up cuyo enlace está down: es la conclusión de la tabla, dicha sin tener que buscarla.

## Subinterfaces y varias direcciones

* **Subinterfaz:** no es hardware, y el dataplane no informa enlace para ella. Su enlace es el **del padre**, y eso es lo que muestra la columna. Los puertos de suscriptores de un proveedor son todos subinterfaces, y una columna vacía justo en ellos no serviría de nada.
* **Una dirección por línea:** una interfaz con IPv4 e IPv6 aparece en dos líneas, con `inet` e `inet6` en la columna `Proto`, y el nombre escrito una sola vez.

# `show interface description`: para qué sirve cada puerto

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

* La última línea cuenta cuántas interfaces tienen descripción.
* La descripción se escribe con `description <texto>` dentro de `interface <nombre>`.
* Se guarda como la **etiqueta de la interfaz en el propio dataplane**, con espacios y todo. Sobrevive a un restart de la VTY y dice lo mismo a quien consulte el dataplane por otro camino.
* La columna viene junto a `Admin` y `Link` a propósito: la pregunta *"¿qué es este puerto?"* casi nunca viene sola. Viene junto con *"¿y está funcionando?"*.

# Ver también

* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la visión general
* [Interfaz: shutdown y no](/s/wiki-es/doc/interfaz-shutdown-y-no-ZZ0oLkOMwA) — lo que baja `shutdown`
