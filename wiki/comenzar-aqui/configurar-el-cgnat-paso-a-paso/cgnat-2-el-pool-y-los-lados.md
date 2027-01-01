# CGNAT 2: el pool y los lados

Segundo paso de la guía de CGNAT: crear el pool (quién se traduce y con qué direcciones públicas) e indicar qué puerto es el interno y cuál el externo.

# 3. Cree el pool

Toda la configuración de CGNAT queda dentro de `nat` y, dentro de él, de `cgnat`. Entre en los dos niveles y cree el pool:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] exit
```

El `exit` del pool vuelve a `cgnat`, que es donde sigue el paso siguiente. El prompt siempre muestra en qué nivel está usted. `top` vuelve directo a `[edit]`, y `commit` también funciona desde dentro del pool, si quiere aplicar antes de salir de él.

| Línea | Qué decide |
|-------|------------|
| `prefix-inside` | Quién se traduce: las direcciones de los suscriptores |
| `prefix-outside` | Con qué direcciones públicas salen |
| `block-size 512` | Cuántos puertos recibe cada suscriptor |
| `ports 1024 65535` | El rango utilizable de cada dirección pública. Por debajo de 1024 quedan los puertos de servicio |
| `policy interleaved` | Suscriptores vecinos salen por direcciones públicas **diferentes**, lo que diluye un bloqueo de reputación en una sola IP |
| `mode deterministic` | El bloque de cada uno sale de una fórmula, sin registro de asignación |
| `tcp-mss auto` | Evita conexiones que se abren y se traban sin ningún error cuando hay un túnel o PPPoE en el camino |


:::info
¿No recuerda qué viene después? **TAB** completa y `?` lista lo que vale en ese punto, con descripción.

:::

# 4. Indique qué puerto es el interno y cuál el externo

El lado del CGNAT es una propiedad de la interfaz, y se escribe en su bloque:

```
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```

* `inside` es el puerto por donde llegan los suscriptores.
* `outside` es el puerto por donde sale el tráfico traducido.

# Próximo paso

[CGNAT 3: revisar y aplicar](/s/wiki-es/doc/cgnat-3-revisar-y-aplicar-f7YYxCfH5t)
