# El backplane: la red interna 128.0.0.0/8

Esta página explica la red interna por la que los contenedores hablan con el sistema, y por qué está aislada en una VRF.


:::info
**En pocas palabras:** el **backplane** es la red interna del equipo, en 128.0.0.0/8, en una VRF propia (`prisma-bp`, tabla 128) que termina en una ruta inalcanzable. Así no oculta direcciones reales de internet ni deja que se filtren paquetes internos.

:::

# Qué es

Los contenedores que necesitan red propia hablan con el sistema por una red interna, el **backplane**, en 128.0.0.0/8. Es el mismo prefijo que usa Juniper entre el motor de enrutamiento y las placas de línea.

|     |     |
|-----|-----|
| Dónde está | En la VRF `prisma-bp` (tabla 128), **nunca** en la tabla principal |
| El sistema | 128\.0.0.1/8 |
| El plano de gestión | 128\.0.0.2 |
| La tabla 128 termina en | Una ruta por defecto inalcanzable |

# Por qué en una VRF

128\.0.0.0/8 es espacio público real. En la tabla principal, el propio equipo perdería los servidores reales en ese prefijo: medido, un servidor en 128.66.0.10 dejó de responderle al equipo.

En una VRF (una tabla de rutas separada), el equipo y los suscriptores siguen alcanzando esas direcciones normalmente.

# Por qué la ruta inalcanzable

Sin ella, lo que la VRF no sabe responder cae en la tabla principal, y los paquetes con origen en el backplane salen del equipo. Medido: sin la ruta, dos paquetes de 128.0.0.2 llegaron al otro lado; con ella, ninguno.

# Cómo saber si está bien

El autotest de arranque verifica el backplane. Cuando está bien, dice:

```
  [ ok ] backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table
```

Cuando no lo está, la línea es un `[FAIL]` que nombra la fuga:

* una ruta por el bridge del backplane en la tabla principal;
* el bridge fuera de la VRF;
* o la tabla sin la ruta inalcanzable.

# Próximo paso

* [El servicio de puertas del sistema](/s/wiki-es/doc/el-servicio-de-puertas-del-sistema-cQOAqRFieg)
