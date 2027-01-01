# show mpls: LDP, etiquetas y RSVP-TE

Esta página muestra cómo responder "¿MPLS está levantado?" sin salir de `prismash`. Úsela al levantar LDP o túneles RSVP-TE, o cuando un camino etiquetado no lleva tráfico.


:::info
**En pocas palabras:** cuatro pantallas cubren LDP y la tabla de etiquetas (`show mpls ldp neighbor`, `binding`, `discovery` y `show mpls table`). `show mpls traffic-eng tunnel` muestra los caminos RSVP-TE.

:::

**MPLS** reenvía paquetes mediante etiquetas cortas en lugar de mirar la dirección de destino en cada salto. **LDP** es el protocolo que distribuye esas etiquetas entre routers vecinos. **RSVP-TE** arma caminos etiquetados elegidos de extremo a extremo.

# LDP y la tabla de etiquetas

| Comando | Responde |
|---------|----------|
| `show mpls ldp neighbor` | Las sesiones LDP con otros routers y el estado de cada una. `OPERATIONAL` es la sesión levantada |
| `show mpls ldp binding` | Para cada prefijo, la etiqueta que dio el equipo (`local`) y la que dio el vecino (`remote`). `imp-null` es el pedido de que el salto anterior quite la etiqueta, e `in use` dice si la etiqueta fue a la tabla que reenvía |
| `show mpls ldp discovery` | Los *hellos*: en qué interfaces encontró LDP un vecino |
| `show mpls table` | Las etiquetas que reenvía el equipo, de qué protocolo vinieron, adónde van y qué etiquetas apilan a la salida |

**Dos respuestas distintas:**

* Un equipo en el que `ldpd` no responde (no hay `mpls ldp` configurado) dice que **no responde**. La pregunta que hay que hacerse es "¿LDP está configurado?".
* `no LDP neighbour` es otra cosa: LDP está levantado y no hay vecino. La pregunta que hay que hacerse es "¿por qué no levanta el vecino?".

# `show mpls traffic-eng tunnel`: los caminos RSVP-TE

Lista cada **LSP** (camino conmutado por etiquetas) que tiene el servicio RSVP-TE del equipo, en uno de tres roles:

* **ingress**: el extremo que lo abrió;
* **transit**: un punto intermedio del camino;
* **egress**: el otro extremo.

Los túneles se configuran con `mpls traffic-eng` y salen del `commit` ya señalizados.

| Columna | Qué dice |
|---------|----------|
| `name`  | El nombre del túnel; solo lo conoce el extremo que lo abrió |
| `role`  | `ingress`, `transit` o `egress` |
| `state` | `up` cuando llegó el Resv y el camino tiene etiquetas; `down` antes |
| `to`    | El destino del túnel |
| `in`, `out` | La etiqueta anunciada aguas arriba y la recibida aguas abajo. `pop` es la etiqueta nula implícita, en la que el salto anterior al final quita la etiqueta, y `-` es el extremo que no tiene ese lado |
| `next`  | El vecino hacia donde sigue el Path |

**Cómo leerlo:**

* Sin ningún camino, el equipo dice `no label switched path`.
* La pantalla viene del estado del propio servicio. Un túnel que el `commit` aceptó pero que todavía no levantó aparece como `down`.
* Un túnel que no aparece es uno que el servicio no recibió.

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
