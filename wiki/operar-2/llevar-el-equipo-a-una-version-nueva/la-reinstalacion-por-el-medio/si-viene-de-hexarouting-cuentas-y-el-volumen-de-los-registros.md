# Si viene de HexaRouting: cuentas y el volumen de los registros

Esta página es para quien tiene un equipo con **HexaRouting**, el nombre anterior del producto. Explica por qué el paquete de Prisma Routing rechaza ese equipo y qué hacer de más en la reinstalación para no perder cuentas ni el año de retención de los registros.


:::info
**En pocas palabras:** nada migra solo. El camino es la [reinstalación por el medio](/s/wiki-es/doc/la-reinstalacion-por-el-medio-feforOcfMj). Antes del `yes`: anote las cuentas y los roles, y anote el UUID del disco de los registros, para montarlo después en la ruta nueva.

:::

# El paquete rechaza, y por qué

El producto cambió de nombre. **Ningún equipo con HexaRouting acepta el paquete de actualización de Prisma Routing**. Lo rechaza antes de escribir cualquier cosa, y dice esto:

```
This box runs HexaRouting, and this artifact installs Prisma Routing.

  The product was renamed and NOTHING MIGRATES.
```

El rechazo es el punto. Todo lo que lleva un equipo instalado cambió de nombre junto con el producto:

| Antes | Ahora |
|-------|-------|
| `/etc/hexarouting/hexarouting.conf` | `/etc/prisma-routing/prisma-routing.conf` |
| `/etc/hexarouting/rollback/` | `/etc/prisma-routing/rollback/` |
| `hexarouting.service` y las demás unidades | `prisma-routing.service` y las demás |
| `hexash`, el shell de login de las cuentas | `prismash` |
| grupos `hexa-admin` y `hexa-cgnat` | `prisma-admin` y `prisma-cgnat` |
| variables `HEXA_*` en `tune.env` | `PRISMA_*` |
| claves de línea de comandos `hexarouting.*` | `prisma-routing.*` |
| `/var/log/hexarouting` | `/var/log/prisma-routing` |

**Ningún programa migra nada de esto.** Si los archivos nuevos se instalaran junto a los antiguos, el equipo volvería del próximo arranque con la configuración antigua en el disco, unidades nuevas que no la ven, interfaces que nadie levantó y operadores cuyo shell de login ya no existe.

**El camino es la reinstalación por el medio**, con los pasos de [La reinstalación por el medio](/s/wiki-es/doc/la-reinstalacion-por-el-medio-feforOcfMj). Hay dos cosas más, y las dos van antes de escribir `yes`.

# 1. Anote las cuentas del producto

Una cuenta creada por la versión antigua tiene `/usr/bin/hexash` grabado como shell en `/etc/passwd`, y ese archivo no existe en el equipo nuevo. La reinstalación ya borra las cuentas; lo que importa es la lista.

**Anote quién tiene cuenta y con qué rol antes de borrar el disco**, porque esa lista no sale de ninguna parte después.

# 2. Conserve el volumen de los registros

`/var/log/hexarouting` es un sistema de archivos separado, con el trail de configuración y el spill del exportador. La reinstalación **no lo borra**, siempre que su disco quede fuera de la instalación. Pero el equipo nuevo busca en `/var/log/prisma-routing`, y no va a mirar en la ruta antigua.

El procedimiento es del operador: un programa que renombrara puntos de montaje bajo obligación de retención sería una migración de datos hecha por alguien que no está mirando.


1. **Antes de reinstalar, anote cuál es el disco de los registros y cómo está montado:**

   ```
   # findmnt -no SOURCE /var/log/hexarouting
   /dev/sdb1
   # blkid /dev/sdb1
   /dev/sdb1: UUID="...." TYPE="ext4"
   ```

   Anote el **UUID**, no el `/dev/sdb1`: los nombres de disco cambian de un arranque a otro, y el UUID no.
2. **Instale la versión nueva apuntando la instalación solo al disco del sistema.** El instalador pregunta en qué disco instalar; el disco de los registros no es ese. Si la máquina tiene espejo de registros, los dos discos del espejo quedan fuera.
3. **En el equipo nuevo, monte el volumen antiguo en la ruta nueva.** El equipo nuevo ya creó `/var/log/prisma-routing` en el disco del sistema; monte el volumen antiguo encima:

   ```
   prisma> start shell
   # mkdir -p /var/log/prisma-routing
   # mount UUID=<el uuid anotado> /var/log/prisma-routing
   # ls /var/log/prisma-routing
   ```

   El `ls` tiene que mostrar los archivos del volumen antiguo: `config-history.log`, que es el trail de configuración, y, si el exportador quedó debiendo registros a un colector, sus archivos de spill.
4. **Déjelo grabado, o el próximo arranque vuelve sin los registros:**

   ```
   # echo "UUID=<el uuid anotado>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
   # systemctl daemon-reload
   # mount -a
   ```
5. **Verifíquelo en el autotest del próximo arranque** (vea abajo).

Los archivos de registro en sí no cambian de formato: lo que estaba escrito sigue legible, y el año de retención que ya corría sigue corriendo.

# Cómo saber si salió bien

En el autotest del próximo arranque, la línea de los registros tiene que decir que el volumen es un **sistema de archivos separado**.


:::warning
Si dice que los registros están en el disco del sistema, el `mount` no funcionó, y lo que se está grabando ahí se va junto con la próxima reinstalación.

:::

# Ver también

* [La reinstalación por el medio](/s/wiki-es/doc/la-reinstalacion-por-el-medio-feforOcfMj) — los pasos de la reinstalación
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — recrear las cuentas
