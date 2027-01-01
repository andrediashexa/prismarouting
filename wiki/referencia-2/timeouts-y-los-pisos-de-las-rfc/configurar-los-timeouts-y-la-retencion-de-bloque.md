# Configurar los timeouts y la retención de bloque

Esta página muestra dónde configurar cada timeout, global o por pool, y el `block-holddown` de los pools BPA.


:::info
**En pocas palabras:** los cuatro timeouts con piso van en `nat` > `cgnat` (global) o dentro del pool (reemplaza al global). Cuatro timeouts solo existen en el pool. Todos se aplican en el lugar: no tumban sesiones.

:::

# Global

En el nivel `nat` > `cgnat`, solo los cuatro timeouts con piso:

```
configure
 nat
  cgnat
   timeout udp 300
   timeout icmp 60
   timeout tcp-transitory 240
   timeout tcp-established 7440
   exit
  exit
 commit
```

Estos globales valen también para los pools NAT64. Los pools NAT64 están en `nat` > `nat64`, pero los timeouts, las interfaces y el log son los de `nat` > `cgnat`, compartidos por los dos.

# Por pool

El valor del pool reemplaza al global; si falta, lo hereda. Un pool acepta los cuatro timeouts globales y otros cuatro que solo existen en él:

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-syn 60
    timeout gre 3600
    timeout port-holddown 8
    timeout alg-expect 30
    exit
   exit
  exit
 commit
```

| Timeout exclusivo de pool | Predeterminado | Qué expira |
|---------------------------|---------------:|------------|
| `tcp-syn`                 | 20 s           | TCP medio abierto, antes de que se complete el handshake |
| `gre`                     | 1800 s         | El mapeo GRE de una llamada PPTP, ocioso |
| `port-holddown`           | 4 s            | Cuánto tiempo espera un puerto liberado antes de reutilizarse |
| `alg-expect`              | 60 s           | Cuánto tiempo espera por el primer paquete un puerto de medios anunciado por un ALG |

El `port-holddown` existe para que un segmento atrasado de la conexión que terminó no caiga en la conexión nueva que tomó el mismo puerto. El suscriptor lo vería como un reset que nadie logra reproducir. El puerto vuelve al bloque del **mismo** suscriptor, así que esto no cambia quién responde por él.

# Retención de bloque, en BPA

En un pool BPA (`mode bpa`), un bloque que quedó ocioso no vuelve al pool al instante. Queda reservado al suscriptor durante `block-holddown` segundos, configurado globalmente en `nat` > `cgnat`. El valor predeterminado es 120 s.

```
configure
 nat
  cgnat
   block-holddown 120
   exit
  exit
 commit
```

* Es la principal palanca del volumen de log. Cada liberación y cada nueva asignación son un registro IPFIX. Con una retención demasiado corta, un suscriptor que hace una pausa entre dos paquetes libera y reasigna el bloque todo el tiempo: dos registros más en el colector en cada pausa.
* El valor mínimo aceptado es 1 s.
* En un pool determinístico, vale solo para los bloques de la `reserve`: el bloque que la fórmula le da a cada suscriptor nunca se libera.

Todos estos ajustes se **aplican en el lugar**: no tumban sesiones.

# Cómo saber si salió bien

```
show this
```

* Dentro de `nat` > `cgnat`, o dentro del pool, `show this` muestra los timeouts configurados en ese nivel.
* El `commit` señala **todo valor por debajo del piso** en el momento en que se aplica el cambio, global y por pool, con los reemplazos ya resueltos. Así el estado queda visible para quien no sabía que debía preguntar.


:::success
Ningún valor señalado por debajo del piso, y `show cgnat top` mostrando a los suscriptores lejos del límite del bloque: el pool está dimensionado sin necesidad de ajustar timeouts.

:::

# Ver también

* [Timeouts y los pisos de las RFC](/s/wiki-es/doc/timeouts-y-los-pisos-de-las-rfc-IgDiScQthb) — la visión general y los pisos
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos por pool
