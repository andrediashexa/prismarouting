# CGNAT: timeouts globales

Esta página muestra los timeouts globales del CGNAT, que valen para todo pool que no tiene timeout propio.

# Ejemplo

```
prisma# [edit nat / cgnat] timeout udp 300
prisma# [edit nat / cgnat] commit
```

Una sesión UDP inactiva hace 300 segundos sale de la tabla, en todo pool que no sobrescribe ese valor.

# Los tipos

Un **timeout** es cuánto tiempo queda en la tabla una sesión inactiva antes de borrarse. `timeout <tipo> <segundos>`, dentro de `cgnat`:

| Tipo | Qué expira |
|------|------------|
| `udp` | sesiones UDP |
| `icmp` | sesiones ICMP |
| `tcp-transitory` | TCP en transición |
| `tcp-established` | TCP establecido |

* Un pool puede sobrescribir esos valores ([Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)). Un pool sin timeout propio hereda el global.
* Un nombre de timeout que no es uno de los cuatro se rechaza en el prompt, con la lista de los que existen.
* Un valor por debajo del mínimo que establece la RFC de ese protocolo **se aplica** y se avisa en el `commit`. La decisión es suya; el aviso existe para que usted decida con conocimiento. Los mínimos, y lo que se rompe por debajo de cada uno, están en [Timeouts y los mínimos de las RFC](/s/wiki-es/doc/timeouts-y-los-pisos-de-las-rfc-IgDiScQthb).

# Próximo paso

* [CGNAT: préstamo de bloques entre workers (rebalance)](/s/wiki-es/doc/cgnat-prestamo-de-bloques-entre-workers-rebalance-dVE5smH9AH)
