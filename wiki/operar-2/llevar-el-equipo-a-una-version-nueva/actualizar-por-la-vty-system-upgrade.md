# Actualizar por la VTY: system upgrade

Esta página muestra el camino corto para actualizar el equipo: el comando `system upgrade`, directo desde la VTY, con el equipo alcanzando internet.


:::info
**En pocas palabras:** `system upgrade` muestra la versión actual y la más nueva; `system upgrade <versión>` descarga, verifica el `sha256` e instala. Después, `save`. El dataplane sigue siendo el antiguo hasta que usted lo reinicie.

:::

# Antes de empezar

* El equipo necesita alcanzar internet y resolver nombres (`dns server`, si la gestión no tiene DNS).
* **Solo** `**root**` **o una cuenta con** `**operator**` puede actualizar (el grupo `prisma-operator`, desde la 0.149.26), como con `system reboot`. La consulta, sin versión, la puede hacer cualquier cuenta.

# Paso a paso


1. Vea qué versión ejecuta el equipo y cuál es la más nueva publicada (no cambia nada):

   ```
   prisma> system upgrade
   ```
2. Actualice a la versión elegida:

   ```
   prisma> system upgrade <versión>
   ```

   Descarga el paquete y el `sha256` del directorio público de versiones, rechaza el paquete antes de abrir cualquier cosa si la suma no coincide, y ejecuta el mismo `upgrade` del [camino manual](/s/wiki-es/doc/actualizar-a-mano-sin-internet-HabiAL1eKN), mostrando todo lo que dice.
3. Al final, dice `upgraded to <versión>` y recuerda el `save`. Ejecute `save`.
4. Elija la hora de reiniciar el dataplane: vea [Reiniciar el dataplane y leer el show version](/s/wiki-es/doc/reiniciar-el-dataplane-y-leer-el-show-version-7f9LwxfaeT).

Una versión igual o más antigua que la del equipo se rechaza: volver de versión es el camino manual.


:::warning
* **Ctrl-C no interrumpe** mientras corre el `upgrade`: un equipo actualizado a medias es peor que una actualización lenta.
* **Si el** `**upgrade**` **se detiene a la mitad**, la VTY dice con qué estado salió y en qué directorio quedó guardado el paquete, para quien vaya a leer qué pasó.

:::

# La descarga

La descarga muestra el progreso y no se queda trabada en una conexión mala.

* Cada pocos segundos, la VTY dice cuánto llegó ya, de cuánto, a qué tasa y cuánto falta (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`).
* Una conexión que pasa 30 s sin recibir nada, que queda por debajo de 125 KB/s (1 Mbit/s) durante 30 s, o que se cae a la mitad, se abandona. El resto se pide en una conexión nueva, desde donde se detuvo, con el nombre resuelto de nuevo y la dirección anterior probada al final. La VTY informa cada una (`resuming at 14.1 MB on a new connection, 2 of 6`).
* Son hasta seis conexiones, y la sexta no se abandona por lenta: un equipo con un enlace lento termina de todos modos.
* Si el paquete descargado no coincide con el `sha256`, se descarga una vez más desde cero, y la VTY lo dice. Si la segunda tampoco coincide, se rechaza y no se cambió nada.

# Lo que cambia justo después

A partir de la versión 0.148.0, la propia VTY pasa a la versión nueva enseguida, sin reboot:

* pocos segundos después del `upgraded to`, el contenedor de gestión se recrea con la imagen nueva;
* la sesión que hizo el upgrade se cae, y el próximo login ya es de la versión nueva;
* un login hecho en esos segundos espera a que vuelva la VTY, hasta 20 segundos, en vez de fallar;
* el contenedor que exporta los registros de CGNAT también pasa a la imagen nueva en ese momento; mientras no vuelve, el propio dataplane retoma el envío.

El dataplane y los daemons de enrutamiento **no** se tocan en este paso y siguen en las imágenes anteriores hasta el reboot o un `system dataplane restart`. Antes de la 0.148.0, la VTY seguía en la versión anterior hasta el reboot, aunque el equipo dijera la versión nueva.

## Las imágenes de las versiones antiguas se borran

Cada upgrade trae cuatro imágenes nuevas. Antes de esta corrección, ninguna se borraba: un equipo de prueba llegó al 96% de la raíz después de una serie de parches.

Ahora, justo después del upgrade y en cada arranque, el equipo borra las imágenes `prisma-*` que ningún contenedor usa y que no son ni de la versión instalada ni de la versión anterior a ella. La anterior se queda, como camino de vuelta.

* El log del arranque (y del `refresh-the-vty`) dice qué se borró y cuánto espacio se recuperó.
* Las imágenes de otros repositorios nunca se tocan.
* Si el equipo no puede decir con certeza qué versión es, no borra nada y dice por qué.

# Lo que el paquete no lleva


:::info
**El paquete no lleva el kernel ni paquetes del sistema.** Lleva los archivos del producto y las imágenes de los contenedores, y nada de lo que instala el Debian de abajo: un equipo actualizado por el paquete sigue con el kernel con el que fue instalado. Una actualización de seguridad del kernel de Debian llega a un equipo solo por el medio de instalación de una versión completa. Por el mismo motivo, el `qemu-guest-agent` que el medio de instalación instala desde la 0.156.0 no llega por el paquete: en una máquina virtual actualizada, instálelo con `apt-get install qemu-guest-agent`, en un shell del equipo.

:::


:::info
**Desde la 0.125.0 el paquete lleva las imágenes de los contenedores**, por eso pesa cerca de 200 MB y no unos pocos megabytes. Un equipo que fue actualizado en vez de instalado, y todavía ejecuta el dataplane y el enrutamiento como servicios de systemd, **pasa a los contenedores en el próximo arranque**, igual que un equipo instalado desde el medio. Un equipo que ya corre en contenedores pasa a usar las imágenes de la versión nueva, y ya no las de la versión anterior.

:::

# Próximo paso

[Reiniciar el dataplane y leer el show version](/s/wiki-es/doc/reiniciar-el-dataplane-y-leer-el-show-version-7f9LwxfaeT)
