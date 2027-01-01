# policy-options: aplicar en BGP

Esta página muestra cómo usar una política en BGP: en los vecinos (`import` y `export`), en cadena, y en los otros puntos del `router bgp` (default, `network`, agregado, anuncio condicional y `table-policy`).


:::info
**En pocas palabras:** `neighbor <vecino> import <política>` filtra lo que llega; `export`, lo que sale. En un vecino BGP, lo que ningún term decidió se **acepta**. Una lista entre corchetes aplica varias políticas en cadena.

:::

# En un vecino: `import` y `export`

Dentro del `router bgp`, en la familia de direcciones, por vecino o por peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Comando | Qué hace |
|---------|----------|
| `neighbor <vecino> import <política>` | La política filtra y modifica lo que llega de ese vecino. |
| `neighbor <vecino> export <política>` | La política filtra y modifica lo que se le anuncia. |

* La política tiene que existir: `import` o `export` de un nombre que ningún `policy-statement` tiene se rechaza en el prompt.
* En un vecino BGP las rutas son de BGP: un term con `from protocol` que no incluya `bgp` no se aplica allí.

## Una cadena de políticas

En lugar de una política, una lista entre corchetes: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.

* La ruta pasa por las políticas en orden; la primera que acepta o rechaza decide.
* `then next policy` pasa la ruta adelante con lo que el term cambió.
* Lo mismo vale para `export [ ... ]` en OSPF e IS-IS.
* Una política no puede aparecer dos veces en la misma cadena.

## Cómo aparece en la configuración vigente

El vecino aparece con la `route-map` a la que se tradujo la política: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, o `PO-BOGONS+CLIENTES-IN` para una cadena. Todos los nombres que empiezan por `PO-` son de esa traducción, y una `route-map` o lista escrita a mano con ese inicio se rechaza.

# En BGP, además del vecino

Dentro del `router bgp`, en la familia de direcciones:

| Comando | Qué hace |
|---------|----------|
| `neighbor <vecino> default-originate policy <política>` | Anuncia la ruta default al vecino mientras haya en la tabla de BGP una ruta que la política acepte. Los `set` de la política van en la default. |
| `network <prefijo> policy <política>` | Origina el prefijo con los `set` de la política. Si ella rechaza, el prefijo no se anuncia. |
| `aggregate-address <prefijo> [summary-only] [policy <política>] [suppress-policy <política>]` | Origina el agregado (una ruta que resume las más específicas). Vea abajo. |
| `neighbor <vecino> advertise <política> exist <condición>` | Anuncia lo que la primera política acepta solo mientras exista en la tabla una ruta que la condición acepte. |
| `neighbor <vecino> advertise <política> non-exist <condición>` | Lo contrario: anuncia solo mientras **no** exista. Es el anuncio de respaldo. |
| `table-policy <política>` | Decide cuáles de las mejores rutas de BGP van a la tabla de enrutamiento y al reenvío. Vea abajo. |

**El agregado.** `policy` da los `set` del agregado. `suppress-policy` retiene las rutas más específicas que ella acepta y deja pasar las demás. `summary-only` retiene todas, y por eso no va junto con `suppress-policy`.

**El** `**table-policy**`**.** La ruta rechazada sigue en BGP y se sigue anunciando; solo no se instala. Acepta `set metric` y `set next-hop`.

**El anuncio condicional.** BGP verifica la condición del `advertise` cada 60 segundos. Para menos, `bgp conditional-advertisement timer <segundos>` en el `router bgp`.

# Cómo saber si salió bien

`show policy` debe listar cada política con el lugar donde se aplicó, por ejemplo `applied: neighbor 10.0.0.2 export`. Vea [policy-options: show policy y los contadores](/s/wiki-es/doc/policy-options-show-policy-y-los-contadores-syaIHiarO2).

# Ver también

* [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) — la página que reúne este tema
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, peer groups y familias de direcciones
