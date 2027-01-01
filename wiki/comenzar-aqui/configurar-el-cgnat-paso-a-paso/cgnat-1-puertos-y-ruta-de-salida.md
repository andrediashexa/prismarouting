# CGNAT 1: puertos y ruta de salida

Primer paso de la guía de CGNAT: ver las placas que tiene el dataplane, asignar direcciones a los dos puertos y crear la ruta de salida. El CGNAT solo funciona sobre un enlace que ya funciona.

# 1. Vea las placas que tiene el dataplane

El **dataplane** es la parte del equipo que reenvía los paquetes.

```
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     down   up     -      -
  enp2s0                     down   up     -      -

  2 interface(s) on the dataplane can forward
```

`Link up` es el cable conectado. `Admin down` es solo porque nadie configuró el puerto todavía. El paso siguiente lo resuelve.

# 2. Asigne direcciones a los dos puertos y la ruta de salida

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description assinantes
prisma# [edit interface enp1s0] ipv4 address 100.64.0.1/22
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] commit
```

| Línea | Para qué |
|-------|----------|
| `ipv4 address 100.64.0.1/22` en `enp1s0` | Es el gateway que usan los suscriptores |
| `ipv4 address 198.51.100.2/30` en `enp2s0` | El enlace con el upstream |
| `0.0.0.0/0 next-hop 198.51.100.1` | La ruta por defecto: por donde sale el tráfico traducido |


:::info
Si los suscriptores **no** están en una red directamente conectada, sino detrás de un BNG que habla con el equipo por un enlace, agregue también la ruta de vuelta hacia ellos, en el mismo bloque: `100.64.0.0/10 next-hop <endereço-do-BNG>`.

:::

# Cómo saber si salió bien

```
prisma# [edit] exit
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   100.64.0.1/22
  enp2s0                     up     up     inet   198.51.100.2/30

  2 interface(s) on the dataplane can forward
```

Y el upstream responde:

```
prisma> ping 198.51.100.1 count 2
```

```
2 packets transmitted, 2 received, 0% packet loss, time 1001ms
```


:::warning
Si el ping no vuelve, deténgase aquí. El CGNAT no puede funcionar sobre un enlace que no funciona.

:::

# Próximo paso

[CGNAT 2: el pool y los lados](/s/wiki-es/doc/cgnat-2-el-pool-y-los-lados-NU7Be6efm8)
