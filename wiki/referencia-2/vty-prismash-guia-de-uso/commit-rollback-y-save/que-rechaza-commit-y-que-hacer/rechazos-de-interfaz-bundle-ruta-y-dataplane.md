# Rechazos de interfaz, bundle, ruta y dataplane

Estos rechazos aparecen cuando la configuración nombra un puerto, un bundle o un próximo salto que no existe en este equipo, o cuando la VTY no alcanza el dataplane. En todos, no se aplica nada.

# `this box has no interface <nombre>` y `interface <nombre>: this box has no such interface`

**Qué significa:** un comando nombra una interfaz que no existe aquí.

* La primera forma viene de una línea de enrutamiento o de CGNAT que apunta a ella.
* La segunda viene de entrar en un bloque `interface` que el equipo no tiene.

**Qué hacer:** `show interface` lista los nombres que tiene el equipo, y de ahí debe salir el nombre. Inventar uno es como empieza el problema.

## En el arranque es distinto: una placa que desapareció no tumba el resto

Si el archivo guardado nombra una placa que el dataplane no tiene cuando el equipo arranca —un módulo SFP que el driver rechazó, una placa retirada del servidor—, el equipo aplica todo lo que no depende de ella. Solo queda afuera lo que depende:

* el bloque de la propia placa y sus subinterfaces;
* un bundle que quedó sin ningún miembro;
* un `track` de VRRP en ella;
* el bloque del FRR y cualquier línea de enrutamiento que la nombre.

La gestión, las rutas y los otros pools levantan normalmente. La consola y el journal avisan con `warning: this box does not have: <placa>`, y lo que quedó afuera aparece en:

```
show configuration pending
```

* Mientras haya algo pendiente, el `save` se rechaza (`save: refused, nothing was written`). La configuración en uso está sin las líneas de la placa, y grabar sería la forma de que el archivo las pierda.
* Cuando la placa aparece, el equipo aplica solo lo que la esperaba: lo mismo que haría un arranque con la placa.
* Si alguien hizo `commit` después del arranque, no pasa el archivo por encima: avisa una vez y deja la decisión en sus manos.
* Por la API, el servicio de health `prisma.v1.Configuration` queda `NOT_SERVING` mientras haya algo pendiente.

Para renunciar a lo pendiente y volver a poder grabar:

```
clear configuration pending
```

# Rechazos de bundle LACP

Un **bundle** (`interface ae<n>`) junta varios puertos físicos en un solo enlace, con el protocolo LACP. Son tres rechazos, cada uno con el nombre del puerto al final:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

| Rechazo | Qué significa | Qué hacer |
|---------|---------------|-----------|
| `a bundle member this box does not have` | un `member` con un puerto que el dataplane no tiene, casi siempre un error de tipeo | corrija el nombre del puerto |
| `a port in two bundles` | el mismo puerto en dos bundles; un puerto solo puede pertenecer a uno | quite el puerto de uno de ellos |
| `a bundle member with config of its own` | un miembro con dirección o lado de CGNAT propio; un miembro deja de reenviar por sí solo | quite la configuración del puerto y póngala en el `ae<n>` |

# `this next hop is on no connected network: <próximo salto>`

**Qué significa:** una ruta estática cuyo próximo salto no está en ninguna red conectada de este equipo. Se aceptaría y nunca reenviaría nada, porque no hay interfaz por donde alcanzar esa dirección.

**Qué hacer:** revise la dirección, o configure la interfaz que debería llevarla.

# `cannot reach the dataplane: <motivo>`

**Qué significa:** la VTY no logró hablar con el dataplane, así que no puede ni aplicar ni verificar. No es un rechazo sobre su cambio: es el equipo diciendo que la mitad de él no está respondiendo.

**Qué hacer:** `show version` dice qué servicios están en pie.

# Ver también

* [Lo que el commit rechaza, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) — todos los mensajes
