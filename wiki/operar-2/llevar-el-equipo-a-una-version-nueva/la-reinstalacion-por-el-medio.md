# La reinstalación por el medio

Cómo llevar el equipo a una versión nueva reinstalando desde el medio. Esta página forma parte de [Llevar el equipo a una versión nueva](/s/wiki/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF).

# La reinstalación desde el medio


:::warning
**Reinstalar borra el disco entero, incluido el volumen de log.**

Ese volumen guarda el trail de configuración - lo que permite decir qué definición de pool estaba vigente en un instante pasado, y sin él la respuesta a una orden judicial sobre el mes pasado deja de ser sostenible - y el spill del exportador, que son registros que el colector todavía no recibió - y, en un equipo que es el BNG, el historial de sesiones PPPoE, que dice quién tenía cada dirección interna. Los registros de bloque en sí no quedan aquí: el equipo los exporta.

Mueren en la reinstalación y **ningún comando de este producto los trae de vuelta**. Un equipo reinstalado sigue respondiendo por el año de retención que ya corría.

:::

## De HexaRouting a Prisma Routing: el paquete rechaza, y por qué

El producto cambió de nombre. **Ningún equipo que ejecute HexaRouting acepta el paquete de actualización de Prisma Routing** — rechaza antes de escribir cualquier cosa, diciendo esto:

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

**Nada de esto lo migra ningún programa.** Si los archivos nuevos se instalaran junto a los antiguos, el equipo volvería del próximo arranque con la configuración antigua en el disco, unidades nuevas que no la ven, interfaces que nadie levantó y operadores cuyo shell de login ya no existe.

**El camino es la reinstalación desde el medio**, con los pasos que ya están en esta página. Dos cosas más, y las dos antes de escribir `yes`:

### Las cuentas del producto tienen que crearse de nuevo

Una cuenta creada por la versión antigua tiene `/usr/bin/hexash` grabado como shell en `/etc/passwd`, y ese archivo no existe en el equipo nuevo. La reinstalación ya borra las cuentas — lo que importa es la lista: **anote quién tiene cuenta y con qué rol antes de borrar el disco**, porque después no sale de ningún lado.

### El volumen de los registros: cómo mantener el año de retención

`/var/log/hexarouting` es un sistema de archivos separado, con el trail de configuración y el spill del exportador. La reinstalación **no lo borra**, siempre que su disco quede fuera de la instalación — pero el equipo nuevo busca en `/var/log/prisma-routing`, y no va a mirar en la ruta antigua.

El procedimiento es este, y le corresponde al operador: un programa que renombrara puntos de montaje bajo obligación de retención sería una migración de datos hecha por quien no está mirando.

**1. Antes de reinstalar, anote cuál es el disco de los registros y cómo está montado:**

```
# findmnt -no SOURCE /var/log/hexarouting
/dev/sdb1
# blkid /dev/sdb1
/dev/sdb1: UUID="...." TYPE="ext4"
```

Anote el **UUID**, no el `/dev/sdb1`: los nombres de disco cambian de un arranque a otro, y el UUID no.

**2. Instale la versión nueva apuntando la instalación solo al disco del sistema.** El instalador pregunta en qué disco instalar; el disco de los registros no es ese. Si la máquina tiene espejo de registros, los dos discos del espejo quedan fuera.

**3. En el equipo nuevo, monte el volumen antiguo en la ruta nueva.** El equipo nuevo ya creó `/var/log/prisma-routing` en el disco del sistema; monte el volumen antiguo encima:

```
prisma> start shell
# mkdir -p /var/log/prisma-routing
# mount UUID=<el uuid anotado> /var/log/prisma-routing
# ls /var/log/prisma-routing
```

El `ls` tiene que mostrar los archivos del volumen antiguo: `config-history.log`, que es el trail de configuración, y, si el exportador quedó debiendo registros a un colector, sus archivos de spill.

**4. Deje esto grabado, o el próximo arranque vuelve sin los registros:**

```
# echo "UUID=<el uuid anotado>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
# systemctl daemon-reload
# mount -a
```

**5. Verifique en el autotest del próximo arranque.** La línea de los registros tiene que decir que el volumen es un sistema de archivos separado. Si dice que los registros están en el disco del sistema, el `mount` no funcionó, y lo que se está grabando ahí se va junto con la próxima reinstalación.

Los archivos de registro en sí no cambian de formato: lo que estaba escrito sigue siendo legible, y el año de retención que ya corría sigue corriendo.

## Lo que no sobrevive

| Qué | ¿Sobrevive a la reinstalación? |
|-----|--------------------------------|
| La configuración vigente | **No.** Tiene que llevarla afuera y escribirla de vuelta |
| Las contraseñas de las cuentas y las comunidades SNMP | **No**, y no se pueden copiar de la pantalla: el equipo las enmascara al imprimir la configuración |
| Las revisiones de rollback | **No**                         |
| El trail de configuración, el spill del exportador y el historial de sesiones PPPoE | **No**                         |
| Lo que ya se exportó a un colector IPFIX | **Sí** - está fuera del equipo, y la reinstalación no lo alcanza |
| Lo que ya se copió a un syslog remoto | **Sí**, por el mismo motivo    |

Las dos últimas líneas son la razón del orden de los pasos de abajo: lo que sobrevive es exactamente lo que ya estaba fuera del equipo antes de que alguien escribiera `yes`.

```mermaid
flowchart TD
    V["1 · anotar la versión actual"] --> T{"¿el paquete de actualización<br/>acepta este equipo?"}
    T -->|sí| U["ejecutar el paquete.<br/><i>el disco no se toca</i>"]
    U --> W["elegir el horario y<br/>reiniciar el dataplane"]
    T -->|no| C["2 · sacar la configuración del equipo"]
    C --> R["3 · verificar que los registros<br/>ya están afuera"]
    R --> Q{"¿registros y trail<br/>están afuera?"}
    Q -->|no| STOP["detenerse.<br/>nada de aquí se reconstruye después"]
    Q -->|sí| I["4 · instalar desde el medio nuevo<br/><i>el disco se borra</i>"]
    I --> P["5 · escribir la configuración de vuelta,<br/>commit, save"]
    P --> S["6 · definir de nuevo contraseñas<br/>y comunidades SNMP"]
```

## 2. Lleve la configuración fuera del equipo

```
prisma> show running-config
```

Es lo que está vigente en este instante. Copie la salida entera fuera de la sesión: está escrita para escribirse de vuelta en el prompt, una línea por vez, y es el único formato de exportación que existe.


:::warning
**Las contraseñas y comunidades SNMP salen enmascaradas.** El equipo no imprime hash de contraseña ni comunidad SNMP en la pantalla, a propósito: un hash que aparece en una pantalla compartida durante un incidente es un hash que salió de la empresa.

La consecuencia es que la copia que usted se llevó **no restaura ningún acceso**. Después de la reinstalación las cuentas y las comunidades se definen de nuevo, a mano. Decida cuáles van a ser **antes** de la ventana.

:::

## 3. Verifique que los registros ya estén fuera del equipo

**Modo BPA.** Los eventos de asignación van al colector IPFIX mientras el equipo trabaja, y lo que ya llegó al colector no se ve afectado. Lo que muere es lo que existe solo en el volumen del equipo. Si la exportación está detenida o atrasada, el hueco entre el colector y el equipo es lo que usted va a perder.

**Modo determinístico.** No hay asignación que exportar: la prueba es el algoritmo más la configuración que estaba vigente, y es el trail el que dice cuál era. Verifique el trail y compare el resumen de arriba con la copia en su syslog remoto:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

Si no hay copia remota del trail, **deténgase aquí**. No se reconstruye después.

## 4. Instale desde el medio nuevo

El procedimiento es el de [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) y no cambia. Tres puntos que son diferentes cuando la máquina no es nueva:

* **El disco destino es el mismo de antes**, con todo lo que tiene, y la confirmación con la palabra `yes` borra el disco entero.
* **La pregunta sobre cuántos gigabytes quedan para el volumen de log vuelve a hacerse.** Responda al menos el mismo número de antes: responder menos deja menos espacio para el trail, para el spill del exportador y, en un equipo que es el BNG, para el historial de sesiones PPPoE, sin que nada lo advierta.
* **Si el equipo tenía espejo de registros en dos discos**, el segundo disco se pregunta de nuevo y se borra con el mismo `yes`.

## 5. Escriba la configuración de vuelta

Entre con la contraseña definida durante la instalación y escriba, en modo de configuración, la configuración que se llevó en el paso 2.

`commit` hace que valga ahora; `save` hace que sobreviva al próximo arranque. Son cosas diferentes y las dos son necesarias: un equipo que recibió la configuración y no la guardó vuelve vacío en el primer reinicio.


:::warning
**Un cambio remoto va con** `**commit confirmed**`**.** Un equipo recién instalado es un equipo en el que nadie verificó todavía qué interfaz es cuál, y es exactamente donde una dirección en el lugar equivocado corta el propio acceso de quien está escribiendo.

:::

## 6. Defina de nuevo lo que salió enmascarado

Las cuentas y sus contraseñas, y las comunidades SNMP. Nada de eso vino en la copia del paso 2, y un equipo que enruta sin que su NMS lo vea es un equipo que nadie va a notar cuando se esté enfermando.

# Ver también

* [Llevar el equipo a una versión nueva](/s/wiki/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — la página que reúne este tema
