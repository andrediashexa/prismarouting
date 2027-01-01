# Calidad del enlace: medir un túnel

Esta página muestra cómo activar la medición de calidad en un túnel y elegir los límites que hacen que un camino se considere malo.


:::info
**En pocas palabras:** `quality probe stamp` para un equipo Prisma en el otro extremo, `quality probe icmp` para otro fabricante. Límites de pérdida, latencia y jitter en `quality threshold`. Sin ningún límite, el túnel solo se mide.

:::

# Ejemplo comentado

En la sucursal, en cada túnel hasta el hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

Cada túnel pasa a medirse con STAMP. Se considera malo con más de 5 % de pérdida, 60 ms de latencia o 30 ms de jitter, sostenidos durante 5 segundos.

# Las sentencias

**Cómo medir**

| Sentencia | Qué hace | Por defecto |
|-----------|----------|-------------|
| `quality probe stamp` | mide con STAMP (RFC 8762): ida y vuelta, y la pérdida y el jitter de **cada sentido**. Para un equipo Prisma en el otro extremo | no medido   |
| `quality probe icmp` | mide con ping (ICMP echo): **solo ida y vuelta**, sin cifra de un sentido. Para un router de otro fabricante | no medido   |
| `... destination <dirección>` | adónde van las sondas; sin ella, el otro extremo del /30 o /31 del túnel | el otro extremo |

**Cuándo el camino es malo**

| Sentencia | Qué hace | Por defecto |
|-----------|----------|-------------|
| `quality threshold loss <1-100>` | la pérdida por encima de la cual el camino es malo, en % | ninguno     |
| `quality threshold latency <1-60000>` | la media de ida y vuelta, en ms | ninguno     |
| `quality threshold jitter <1-60000>` | la diferencia media entre dos idas y vueltas seguidas, en ms | ninguno     |

**Cuándo cambiar**

| Sentencia | Qué hace | Por defecto |
|-----------|----------|-------------|
| `quality hold <0-3600>` | segundos que el camino tiene que estar malo, o bueno de nuevo, antes de cambiar | 10          |
| `quality hysteresis <0-90>` | cuánto por debajo de cada límite, en %, tiene que estar el camino para volver | 20          |

Los tres límites pueden ir en una sola línea o en líneas separadas, y cualquiera puede faltar.


:::info
**Sin ningún límite, el túnel se mide y nunca se degrada.** Sirve para mirar las cifras antes de decidir los límites.

:::

# Quién responde a las sondas

**Todo equipo responde STAMP en todo túnel**, por sí solo. El hub no necesita configuración para que la sucursal lo mida, y viceversa. Un equipo de otro fabricante que hable STAMP o TWAMP Light también recibe respuesta, en un túnel. En la WAN, nunca.

# Lo que verifica el `commit check`

* Rechaza sentencias `quality` sin `quality probe`.
* Rechaza un túnel sin dirección adonde sondear (un /24 sin `destination`).
* Avisa cuando una sesión BGP por el túnel no tiene política de importación: es por ella que la degradación llega a las rutas.

# Próximo paso

[Calidad del enlace: qué hace la degradación en BGP](/s/wiki-es/doc/calidad-del-enlace-que-hace-la-degradacion-en-bgp-yt8IkiDead)
