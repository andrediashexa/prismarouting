# Llevar el equipo a una versión nueva

Esta página muestra cómo poner una versión nueva de Prisma Routing en un equipo que ya está en producción. Existen dos caminos, y cuestan cosas muy diferentes: aquí usted ve cuál es el suyo, qué cuesta cada uno y en qué orden hacerlo.


:::info
**En pocas palabras:** el camino normal es el **paquete de actualización** (`system upgrade <versión>`): cambia los archivos del producto, no toca el disco y solo pide un reinicio del dataplane, a la hora que usted elija. La **reinstalación desde el medio** borra el disco entero y solo se usa cuando el paquete rechaza o la máquina es nueva. En los dos casos: `save` antes de reiniciar.

:::

# Cuál de los dos es el suyo

|     | El paquete de actualización | La reinstalación desde el medio |
|-----|-----------------------------|---------------------------------|
| Cuándo | Siempre que el paquete acepte el equipo | Cuando el paquete rechaza, o cuando la máquina es nueva |
| El disco | Intacto                     | **Borrado**                     |
| Configuración, cuentas, comunidades SNMP | Se mantienen                | Desaparecen                     |
| Trail de configuración y spill del exportador | Se mantienen                | Desaparecen                     |
| Interrupción | Solo el reinicio del dataplane, y en el horario que usted elija | La ventana entera, con arranque desde el medio |
| Publicado para | Toda versión, a partir de la 0.79.0 | Solo las versiones completas (las que cambian el primer o el segundo número) |
| Tamaño de la descarga | Cerca de 200 MB, con las imágenes de los contenedores | Cientos de megabytes            |

**El paquete es el camino normal.** La reinstalación existe para la máquina nueva y para el caso en que la versión nueva cambia la plataforma debajo del producto. Usted no necesita adivinar: el paquete lo verifica solo y **rechaza antes de escribir cualquier cosa**, diciendo qué tiene el equipo y qué necesita la versión nueva.


:::warning
**Ejecute** `**save**` **después de actualizar y antes de reiniciar.** Dos cambios de forma hacen que un equipo actualizado rechace su propio archivo guardado en el arranque y arranque **sin ninguna configuración**:

* a partir de la 0.125.2, el CGNAT está en los niveles `nat` > `cgnat`, y la forma de una línea (`nat cgnat pool ...`, `nat cgnat interface ...`) ya no se acepta. **Esto vale para todo equipo que tiene CGNAT configurado**;
* a partir de la 0.122.10, la forma `route <prefijo> <próximo-salto>` dentro de `router static` ya no se acepta.

La configuración sigue vigente después del paquete, porque este no reinicia nada, y el `save` graba lo que está vigente ya en la forma nueva. Es solo eso: `save`, y solo entonces reiniciar. Para revisarlo antes, `show running-config` ya muestra el bloque `nat` > `cgnat` que va a grabar el `save`.

Las revisiones de rollback anteriores a la actualización siguen en la forma antigua, y el `save` no llega a ellas. Volver a una de ellas después de actualizar se rechaza: el `commit check` señala la línea en la forma antigua y no se aplica nada. Si necesita volver a la configuración de antes, primero vuelva el equipo a la versión anterior.

:::

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [Actualizar por la VTY: system upgrade](/s/wiki-es/doc/actualizar-por-la-vty-system-upgrade-nCZEq5OSlc) | el camino corto, con el equipo alcanzando internet |
| [Actualizar a mano, sin internet](/s/wiki-es/doc/actualizar-a-mano-sin-internet-HabiAL1eKN) | descargar, verificar y ejecutar el paquete; qué toca y qué no toca |
| [Reiniciar el dataplane y leer el show version](/s/wiki-es/doc/reiniciar-el-dataplane-y-leer-el-show-version-7f9LwxfaeT) | el paso que cuesta algo, y cómo saber si el equipo ya ejecuta la versión nueva |
| [La reinstalación por el medio](/s/wiki-es/doc/la-reinstalacion-por-el-medio-feforOcfMj) | cuando el paquete rechaza: la reinstalación, paso a paso |

## Cuando el paquete rechaza

El rechazo viene con las dos versiones de la plataforma escritas: la que tiene el equipo y la que necesita la versión nueva. Ocurre cuando la versión nueva trae también una plataforma nueva debajo. El paquete lleva solo los archivos del producto: no instala ningún paquete del sistema y no accede a la red.

En ese caso el camino es el medio de instalación, y borra el disco. **Lea** [**La reinstalación por el medio**](/s/wiki-es/doc/la-reinstalacion-por-el-medio-feforOcfMj) **entera antes de empezar.**

# Cómo saber si salió bien

**Después del paquete de actualización:**

* `show version` trae la versión nueva en la primera línea, la de Prisma Routing instalado. La línea `plugin` solo se pone al día después de reiniciar el dataplane (`system dataplane restart` o un reboot); hasta entonces queda en el build antiguo, a propósito.
* Después del reinicio del dataplane, la línea `plugin` pasa a coincidir con la primera, y el párrafo de divergencia desaparece.
* La configuración sigue ahí: `show running-config` trae de vuelta lo que ya estaba vigente, sin que nadie escriba nada.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.

**Después de la reinstalación:**

* El autotest del primer arranque sale **sin ninguna línea** `**[FAIL]**`.
* `show version` responde con la versión nueva, y la línea `plugin` coincide con ella desde el primer arranque: el equipo entero arrancó nuevo, así que no hay build antiguo cargado.
* `show running-config` trae de vuelta lo que usted escribió, comparable línea por línea con la copia del paso 2, menos los valores enmascarados.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.


:::success
Autotest sin `[FAIL]`, `show version` en la versión nueva y un suscriptor traduciendo: el cambio terminó.

Si el camino fue la reinstalación, lo que **no** vuelve es lo que no salió del equipo antes. Por eso los pasos 2 y 3 vienen antes del 4, y no después.

:::

# Ver también

* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) - el instalador en detalle, el volumen de registros y el espejo en dos discos
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) - qué guarda el trail y cómo verificar que no fue adulterado
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) - el otro cambio que cuesta una interrupción, y cómo medirlo antes
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) - las cuentas y los roles que recrea el paso 6 de la reinstalación
