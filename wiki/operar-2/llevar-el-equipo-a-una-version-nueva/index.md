# Llevar el equipo a una versión nueva

Cómo instalar una versión nueva de Prisma Routing en un equipo que ya está en producción. Existen dos caminos y cuestan cosas muy diferentes: el **paquete de actualización**, que cambia los archivos del producto y no toca el disco, y la **reinstalación desde el medio de instalación**, que borra el disco entero. Esta página dice cuál de los dos es el suyo, qué cuesta cada uno y en qué orden hacerlo.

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

**El paquete es el camino normal.** La reinstalación existe para la máquina nueva y para el caso en que la versión nueva cambia la plataforma debajo del producto. Usted no necesita adivinar cuál es: el paquete lo verifica solo y **rechaza antes de escribir cualquier cosa**, diciendo qué tiene el equipo y qué necesita la versión nueva.

# El paquete de actualización

**El camino corto es desde la propia VTY**, con el equipo alcanzando internet (y resolviendo nombres: `dns server`, si la gestión no tiene DNS):

```
prisma> system upgrade
prisma> system upgrade <versión>
```

Sin versión, dice qué versión ejecuta el equipo y cuál es la más nueva publicada, y no cambia nada. Con la versión, descarga el paquete y el `sha256` del directorio público de versiones (el mismo del paso 2), rechaza el paquete antes de abrir cualquier cosa si la suma no coincide, y ejecuta el mismo `upgrade` de los pasos de abajo, mostrando todo lo que dice. Una versión igual o más antigua que la del equipo se rechaza: volver de versión es el camino manual.

Tres cosas que hay que saber de él:

* **Solo** `**root**` **o una cuenta con** `**operator**` **puede ejecutarlo** (el grupo `prisma-operator`, desde la 0.149.26), como `system reboot`. La consulta, sin versión, la puede hacer cualquier cuenta.
* **Ctrl-C no interrumpe** mientras el `upgrade` se ejecuta: un equipo actualizado a medias es peor que una actualización lenta.
* **Si el** `**upgrade**` **se detiene a la mitad**, la VTY dice con qué estado salió y en qué directorio quedó guardado el paquete, para quien vaya a leer lo que pasó.

**La descarga muestra el progreso y no se queda atascada en una conexión mala.** Cada pocos segundos la VTY dice cuánto llegó ya, de cuánto, a qué tasa y cuánto falta (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`). Una conexión que pasa 30 s sin recibir nada, que queda por debajo de 125 KB/s (1 Mbit/s) durante 30 s, o que se cae a la mitad se abandona, y el resto se pide en una conexión nueva, desde donde se detuvo, con el nombre resuelto de nuevo y la dirección anterior intentada en último lugar; la VTY informa cada una (`resuming at 14.1 MB on a new connection, 2 of 6`). Son hasta seis conexiones, y la sexta no se abandona por ser lenta: un equipo con enlace lento termina de todos modos. Si el paquete descargado no coincide con el `sha256`, se descarga una vez más desde cero, y la VTY lo dice; si la segunda tampoco coincide, se rechaza y no se cambió nada.

Al final dice `upgraded to <versión>` y recuerda el `save`. Vale lo mismo que para el camino manual: `save` antes de reiniciar, y el dataplane sigue siendo el antiguo hasta que usted elija la hora del paso 4.

A partir de la versión 0.148.0, la propia VTY pasa a la versión nueva enseguida, sin reinicio: pocos segundos después del `upgraded to`, el contenedor de gestión se recrea con la imagen nueva, la sesión que hizo el upgrade se cae y el próximo login ya es de la versión nueva. Un login hecho en esos segundos espera a que vuelva la VTY, hasta 20 segundos, en lugar de fallar. El contenedor que exporta los registros de CGNAT también pasa a la imagen nueva en ese momento; mientras no vuelve, el propio dataplane retoma el envío. El dataplane y los daemons de enrutamiento **no** se tocan en este paso y siguen en las imágenes anteriores hasta el reinicio o un `system dataplane restart`. Antes de la 0.148.0, la VTY seguía en la versión anterior hasta el reinicio, aunque el equipo indicara la versión nueva.

**Las imágenes de las versiones antiguas se borran.** Cada upgrade carga cuatro imágenes nuevas, y antes de esta corrección no se borraba ninguna: un equipo de prueba llegó al 96% de la raíz después de una serie de parches. Ahora, justo después del upgrade y en cada arranque, el equipo borra las imágenes `prisma-*` que ningún contenedor usa y que no son ni de la versión instalada ni de la versión anterior a ella — esta se queda, como camino de vuelta. El log del arranque (y del `refresh-the-vty`) dice qué se borró y cuánto espacio se recuperó. Las imágenes de otros repositorios nunca se tocan, y si el equipo no puede decir con certeza qué versión es, no borra nada y dice por qué.

Los pasos de abajo son el mismo proceso a mano, para un equipo que no alcanza internet.


:::info
**El paquete no lleva el kernel ni paquetes del sistema.** Lleva los archivos del producto y las imágenes de los contenedores, y nada de lo que instala el Debian de abajo: un equipo actualizado con el paquete sigue con el kernel con el que fue instalado. Una actualización de seguridad del kernel de Debian llega a un equipo solo por el medio de una versión completa. Por el mismo motivo, el `qemu-guest-agent` que el medio instala desde la 0.156.0 no llega por el paquete: en una máquina virtual actualizada, instálelo con `apt-get install qemu-guest-agent`, en un shell del equipo.

:::


:::info
**Desde la 0.125.0 el paquete lleva las imágenes de los contenedores**, por eso tiene cerca de 200 MB y no algunos megabytes. Un equipo que fue actualizado en lugar de instalado, y todavía ejecuta el dataplane y el enrutamiento como servicios de systemd, **pasa a los contenedores en el próximo arranque**, igual que un equipo instalado desde el medio. Un equipo que ya se ejecuta en los contenedores pasa a usar las imágenes de la versión nueva, y ya no las de la versión anterior.

:::

## 1. Anote la versión que se está ejecutando

```
prisma> show version
```

Guarde la salida entera en el ticket de cambio. Es lo que dice de dónde vino el equipo, y es con ella que usted compara al final.

## 2. Descargue el paquete de la versión nueva

Cada versión está en una carpeta propia en <https://prismarouting.com.br/releases/>, con el paquete y su `sha256` lado a lado. La carpeta `latest/` ofrece siempre el paquete de actualización más nuevo y, a su lado, la ISO más nueva, cada uno con su `sha256`. El medio de instalación solo existe para las versiones completas: una versión que cambia solo el tercer número publica únicamente el paquete de actualización, y entonces la ISO en `latest/` es la de la última versión completa. Eso es lo que quieren decir los números: una versión que cambia solo el tercer número cambia solo lo que lleva el paquete; el kernel, el VPP, el FRR y el propio medio solo cambian en una versión que cambia el primero o el segundo. En el propio equipo, reemplazando `<versión>` por el número:

```
curl -fO https://prismarouting.com.br/releases/<versión>/prisma-routing-<versión>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<versión>/prisma-routing-<versión>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<versión>-upgrade.tar.gz.sha256
```

Continúe solo si la última línea termina en `OK`. Cualquier otra respuesta quiere decir que el archivo que llegó no es el que se publicó. Descárguelo de nuevo y no ejecute el paquete.

La carpeta tiene todas las versiones que todavía saben actualizar un equipo, a partir de la 0.79.0, que fue la primera con el nombre actual. En las versiones de la 0.79.0 a la 0.82.0 el `sha256` se calculó cuando el archivo se copió ahí, porque esas versiones se publicaron sin él.


:::warning
**Ejecute** `**save**` **después de actualizar y antes de reiniciar.** Dos cambios de forma hacen que un equipo actualizado rechace su propio archivo guardado en el arranque y suba **sin ninguna configuración**:

* a partir de la 0.125.2, el CGNAT está en los niveles `nat` > `cgnat`, y la forma de una línea (`nat cgnat pool ...`, `nat cgnat interface ...`) ya no se acepta. **Esto vale para todo equipo que tenga CGNAT configurado**;
* a partir de la 0.122.10, la forma `route <prefijo> <próximo-salto>` dentro de `router static` ya no se acepta.

La configuración sigue vigente después del paquete, porque no reinicia nada, y el `save` graba lo que está vigente ya en la forma nueva. Es solo eso: `save`, y solo entonces reiniciar. Para verificar antes, `show running-config` ya muestra el bloque `nat` > `cgnat` que el `save` va a grabar.

Las revisiones de rollback anteriores a la actualización siguen en la forma antigua, y el `save` no llega a ellas. Volver a una de ellas después de actualizar se rechaza: el `commit check` señala la línea en la forma antigua y no se aplica nada. Si necesita volver a la configuración de antes, vuelva primero el equipo a la versión anterior.

:::

## 3. Descomprima y ejecute

```
tar xzf prisma-routing-<versión>-upgrade.tar.gz
cd prisma-routing-<versión>-upgrade
sudo sh upgrade
```

El paquete verifica la plataforma del equipo, cambia los archivos del producto y dice, archivo por archivo, qué escribió. Si la plataforma no coincide, se detiene ahí mismo y **no se escribió nada**: el equipo sigue exactamente como era antes del comando.


:::info
**La configuración no se toca.** `/etc/prisma-routing/prisma-routing.conf`, las revisiones de rollback y el ajuste de tuning que usted editó siguen donde estaban. El paquete reescribe los archivos del producto, no los suyos.

**Con una excepción, hecha una sola vez, para que nada cambie solo: la MTU, al pasar a la 0.152.1 desde una versión anterior.** Hasta la 0.152.1 una interfaz sin `mtu` subía en 9000; a partir de ahí sube en 1500. Para que el equipo siga como estaba, el paquete escribe `mtu 9000` en toda interfaz de la configuración guardada que no tenía `mtu` (y en las revisiones de rollback, manteniendo sus fechas), dice cuáles fueron en la salida — el bloque `==> interface MTUs` — y registra en el `show log` la línea "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." con la lista. También deja `/etc/prisma-routing/mtu-9000-kept`: con ese archivo, la placa sigue aceptando tramas de hasta 9000, como antes. Un `no mtu` suyo después de eso se respeta y no vuelve: la interfaz pasa a 1500.

:::

## 4. Elija cuándo reiniciar el dataplane

Este es el paso que cuesta algo, y es suyo.

El paquete cambia el dataplane **en disco** y no reinicia nada. Hasta el próximo reinicio del dataplane, el equipo sigue traduciendo con el dataplane antiguo, que ya estaba cargado en memoria.

Quien cuenta esa historia es la línea `plugin` del `show version`, y **no** la línea `dataplane`. La pantalla tiene, en este orden: la versión de Prisma Routing instalada, en la primera línea; `dataplane:`, la versión del propio VPP; `plugin:`, el build con que se cargó el dataplane; `routing:`, la de FRR; y `daemons:`, los daemons de enrutamiento que se están ejecutando.

La línea `dataplane` es la del VPP y no se mueve en un cambio de versión de Prisma Routing. La que queda atrás es `plugin`: es el build con que se cargó el dataplane en el último arranque. Compárela con el número de la **primera** línea - y cuando las dos no coinciden el equipo lo dice en voz alta, con un párrafo debajo de la línea `plugin` que explica que solo un reinicio del dataplane las iguala. Cuando coinciden no dice nada, que es el estado normal.

La línea `plugin` responde de cuatro maneras, y tres de ellas no son divergencia: que el build es tal, que el dataplane no está respondiendo, que el dataplane respondió y no informa ningún build, o que no hay con qué comparar.

Cuando llegue la hora, el reinicio se hace desde la propia VTY:

```
prisma> save
prisma> system dataplane restart
```

Dice lo que cuesta antes de actuar y luego actúa, sin preguntar. Ejecuta de nuevo el ajuste de tuning, sube el dataplane en las imágenes y el plugin de la versión nueva, y reaplica la configuración **guardada** cuando vuelve — por eso el `save` antes. Cuando termina, `show interface` dice cuándo el equipo volvió a reenviar. El final del propio `upgrade` lista las mismas opciones, con el costo de cada una.


:::warning
**Reiniciar el dataplane tira todas las sesiones y todos los bloques de puertos.** Cada suscriptor detrás del equipo vuelve a traducirse desde cero. Es rápido, pero no es gratis, y por eso el paquete no lo hace por su cuenta.

Un reinicio del equipo hace lo mismo. En los dos casos la detención es ordenada: antes de salir, el dataplane cierra en el log cada bloque que tenía.

:::

Mientras la línea `plugin` esté detrás de la primera, el equipo está ejecutando un producto nuevo con un dataplane antiguo. Es un estado válido y previsto, pero no es donde el equipo debe pasar la semana.

# Cuando el paquete rechaza

El rechazo viene con las dos versiones de la plataforma escritas, la que tiene el equipo y la que necesita la versión nueva. Ocurre cuando la versión nueva trae también una plataforma nueva debajo, y el paquete lleva solo los archivos del producto: no instala ningún paquete del sistema y no accede a la red.

En ese caso el camino es el medio de instalación, y borra el disco. **Lea la sección de abajo entera antes de empezar.**

La reinstalación tiene página propia:

| Página | Qué trae |
|--------|----------|
| [La reinstalación por el medio](/s/wiki/doc/la-reinstalacion-por-el-medio-feforOcfMj) | la reinstalación por el medio, paso a paso |

# Cómo verificar

**Después del paquete de actualización:**

* `show version` trae la versión nueva en la primera línea, la de Prisma Routing instalado. La línea `plugin` solo la acompaña después de que se reinicie el dataplane (`system dataplane restart` o un reinicio), y hasta entonces queda en el build antiguo a propósito.
* Después del reinicio del dataplane la línea `plugin` pasa a coincidir con la primera, y el párrafo de divergencia desaparece.
* La configuración sigue ahí: `show running-config` trae de vuelta lo que ya estaba vigente, sin que nadie escriba nada.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.

**Después de la reinstalación:**

* El autotest del primer arranque sale **sin ninguna línea** `**[FAIL]**`.
* `show version` responde con la versión nueva, y la línea `plugin` coincide con ella desde el primer arranque: el equipo entero subió nuevo, así que no hay build antiguo cargado.
* `show running-config` trae de vuelta lo que usted escribió, comparable línea por línea con la copia del paso 2, menos los valores enmascarados.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.


:::success
Autotest sin `**[FAIL]**`, `show version` en la versión nueva y un suscriptor traduciendo: el cambio terminó.

Si el camino fue la reinstalación, lo que **no** vuelve es lo que no salió del equipo antes. Por eso los pasos 2 y 3 vienen antes del 4, y no después.

:::

# Ver también

* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) - el instalador en detalle, el volumen de registros y el espejo en dos discos
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) - qué guarda el trail y cómo verificar que no fue adulterado
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) - el otro cambio que cuesta una interrupción, y cómo medirla antes
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) - las cuentas y los roles que recrea el paso 6
