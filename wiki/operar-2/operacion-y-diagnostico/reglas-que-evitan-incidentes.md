# Reglas que evitan incidentes

Las reglas de operación que existen porque algo ya tumbó un equipo. Esta página forma parte de [Operación y diagnóstico](/s/wiki/doc/operacion-y-diagnostico-iHMcBJQ91I).

# Reglas que evitan incidentes

## Qué placa toma el dataplane, y cuál queda con Linux

DPDK le quita la NIC a Linux: la placa que toma el dataplane deja de existir para el sistema, y lo que llegaba al equipo por ella pasa a llegar por el par que el dataplane mantiene del lado de Linux.

Sin que nadie configure nada, el equipo toma **todas** las placas de red que tiene, menos **una reservada a Linux** — la de la red de gestión que se indicó en la instalación; quien respondió `none` allí, que es el valor por defecto del instalador, no reservó ninguna. La reserva nunca se queda con la última placa: en un equipo de una sola placa, esa placa va al dataplane, y la dirección de gestión va junto con ella al par del lado de Linux, con la misma MAC y el mismo gateway. `show hardware` indica qué placas tomó el equipo, cuál lleva la ruta por defecto, y por qué.

El camino de vuelta — dirección, MAC y gateway — se lee **de la propia placa, en el arranque que la toma**, antes de que salga de Linux. Una placa cuyo camino de vuelta no puede leerse **no se toma**. Y si el dataplane no logra arrancar, el equipo devuelve las placas al driver del kernel por sí solo.

Para elegir la placa a mano — en una máquina con varias placas, en la que solo una lleva suscriptores —, indique cuál en `system` > `dataplane`:

```
configure
system
dataplane
interface enp2s0
commit
```

La placa nombrada se toma **sin importar la ruta que lleve**, y pasa a ser la única. Ya no hay rechazo en el prompt por ser la placa por la que usted está conectado: el equipo nuevo se configura en la consola, y es allí donde se toma esa decisión. `no interface`, en el mismo lugar, devuelve la elección al equipo — la regla automática de arriba.


:::warning
**El** `**commit**` **guarda la elección y no reinicia el dataplane.** La placa cambia de dueño en el próximo arranque, o con `system dataplane restart` — ambos cortan el reenvío por algunos segundos y descartan el bloque de puertos de todos los suscriptores. El propio `commit` indica si la placa elegida es la que lleva su sesión. Elija la ventana.

:::

## Un cambio remoto va con red de seguridad

```
commit confirmed 5
```

Aplica ahora y se deshace solo en 5 minutos si usted no confirma. Si el cambio corta su propio acceso, la máquina se recupera.

El plazo es del **equipo**, no de la sesión: salir de la VTY, perder el SSH, cerrar la consola o reiniciar la máquina no cancela la reversión. Solo `commit` la cancela. Y tres cambios se convierten en `commit confirmed 10` aunque usted no lo pida — cualquier cosa en `ssh`, cualquier cosa en `user`, y un `commit cutoff` —, porque son los que pueden cortar la sesión en la que usted está escribiendo.

Entregar al dataplane la placa por la que se alcanza el equipo **no** está entre ellos: el equipo lee el camino de vuelta de la placa en el arranque que la toma, y no hay ventana alguna para confirmar esa entrega. **Un procedimiento que indique reiniciar, volver a entrar y escribir** `**commit**` **para conservar la placa ya no vale**, y el `commit` adicional no hace nada.

## `commit` no es `save`

`commit` hace que valga ahora. `save` graba en disco. Una configuración con commit y sin guardar **desaparece en el próximo arranque**.

## Antes de tocar el prefijo de un pool

```
show configuration compare    qué cambia
commit check                  valida sin tocar el equipo
commit                        aplica, o rechaza si hay re-mapeo
```

El `commit check` informa el re-mapeo: la cuenta exacta y dos suscriptores de ejemplo, sin tocar el equipo. Si aparece, usted va a tirar las sesiones de todos los suscriptores de ese pool al aplicar. Eso es lo esperado — pero tiene que ser una decisión, con ventana. El `commit` común rechaza el cambio hasta que se pida por su nombre, con `commit remap`.

## Recuperar un equipo que quedó inalcanzable

Si el dataplane tomó la placa por la que se administraba el equipo y el camino de vuelta no funcionó, el equipo salió de la red en el instante en que arrancó el dataplane. Desde la consola, apunte el dataplane a la placa de los suscriptores, y solo a ella:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit] commit
prisma# [edit] exit
prisma> save
```

Con una placa nombrada, todas las demás quedan con Linux. **Después reinicie** — o use `system dataplane restart`, que devuelve todas las placas al kernel, rehace la elección y vuelve a arrancar el dataplane.


:::warning
Reiniciar no es exceso de celo: el `commit` solo guarda la elección, porque cambiar la placa de dueño corta el reenvío y el bloque de puertos de todos los suscriptores. Quien elige la ventana es usted — y hasta entonces la placa sigue con quien estaba.

:::

Un equipo sin interfaz de dataplane parece un equipo funcionando — responde, registra logs y acepta configuración, solo que no reenvía. Por eso el self-test dice que no tiene interfaz de dataplane y dice qué escribir para darle una.

## El autotest de arranque dice que la placa fue entregada y nada lleva la dirección

Cuando el dataplane toma la placa por la que se alcanza el equipo - en un equipo de una sola placa, es lo que ocurre sin que nadie lo pida -, el equipo lee de esa placa, en el mismo arranque y antes de sacarla de Linux, el camino de gestión que va a necesitar de vuelta: la dirección con la máscara, la MAC y el gateway. Esa dirección vuelve al par `linux_cp` de la interfaz, y la ruta por defecto a Linux detrás de él. Es por ese par que el equipo pasa a ser alcanzable.

Si el par no existe, no hay adónde volver la dirección. El equipo arranca reenviando y **sin que nadie pueda llegar a él** - solo por la consola, en el lugar donde está. El autotest de arranque lo dice en la consola, en cada arranque, y lo dice como falla y no como advertencia:

```
  [FAIL] this box handed its only card over and NO pair carries the address
        The card this box is reached on was given to the dataplane, and the
        linux_cp pair is where the address the box answers on goes back.
        Without one it comes up forwarding and unreachable from anywhere but
        its console.
        the way back it computed on this boot: enp1s0 192.0.2.10/24
        52:54:00:00:00:01
        without a pair: enp1s0
        give each one an 'interface' block in prismash, and commit:
        the block pairs it under its own name.
```

La línea del camino de gestión es la que interesa primero: es la dirección que tenía el equipo, y quien está en la consola no tiene otro lugar de donde sacarla. La corrección es darle al puerto un bloque `interface`: la placa lleva en el dataplane el nombre que tenía en Linux, y cualquier bloque para ella crea el par con ese mismo nombre. `linux-name` solo hace falta para elegir otro:

```
configure
interface enp1s0
 no shutdown
 exit
commit
```

Después `exit` y `save`. El `save` no es opcional aquí: sin él el par desaparece en el próximo arranque y el equipo vuelve al mismo lugar.


:::info
Un equipo que **no** entregó ninguna placa y **no** corre protocolo de enrutamiento sigue recibiendo solo una advertencia por no tener par - `[warn] no linux_cp pair on:`. No está roto: reenviar CGNAT sin protocolo de enrutamiento es una configuración legítima de este producto, y una verificación que quedara en rojo en él sería una verificación que todo el mundo aprende a ignorar.

:::

## Murió un disco debajo del espejo de los registros

En un equipo instalado con los registros en dos discos, la muerte de uno de ellos **no tira nada**: el volumen sigue montado, la grabación continúa, el equipo sigue reenviando. Solo avisa el autotest de arranque, y avisa en cada arranque:

```
  [FAIL] the records mirror is DEGRADED: 1 of 2 disks (vda3)
```

Esto es visita al sitio, aunque el equipo esté funcionando: lo que queda es una sola copia, y la próxima falla pierde el año entero. Quien quiera verificar sin esperar al próximo arranque:

```
cat /proc/mdstat
```

`[2/2] [UU]` son los dos discos; `[2/1] [U_]` es uno solo.

Después de cambiar el disco, particiónelo y devuelva la partición al arreglo:

```
printf 'label: gpt\n,,R\n' | sfdisk --wipe=always /dev/<disco nuevo>
mdadm --add /dev/md0 /dev/<disco nuevo>1
```

La copia se reanuda sola y el autotest de arranque pasa a decir `REBUILDING` con el porcentaje - eso es la corrección ocurriendo, no un defecto. Cuando termina, vuelve a `[ ok ] records mirrored on 2 disks`.


:::info
**¿Murió el disco del sistema, y no el del espejo?** El equipo no arranca solo - es reinstalación. Los registros del disco sobreviviente siguen siendo legibles en otra máquina: monte su partición en cualquier Linux con `mdadm --assemble --run /dev/md0 /dev/<partición>` y luego `mount /dev/md0 /mnt`. No se pierde nada por no tener el otro disco.

:::

## El autotest de arranque dice que las claves SSH no se generaron en este equipo

En cada arranque el autotest compara las claves de host del SSH con el sistema de archivos en el que están guardadas. Un archivo no puede tener contenido más antiguo que él mismo: si las claves son más antiguas que el sistema de archivos, no nacieron en este equipo — vinieron listas, dentro de la imagen del sistema. En ese caso el autotest avisa, y avisa como falla:

```
  [FAIL] the ssh host keys were not generated on this box
```

Esto importa porque una clave de host que vino lista de afuera es la misma en todo equipo instalado desde ese medio, y su mitad privada está dondequiera que esté el medio. Quien tenga esa mitad puede hacerse pasar por este equipo en una sesión SSH, **y el cliente de quien administra no se queja**: la huella digital que guardó es exactamente la que recibió.

La corrección es que el equipo genere las suyas. En la consola:

```
rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
ssh-keygen -A
systemctl restart ssh
```


:::warning
**Después de esto, toda máquina que ya tenía este equipo en el** `**known_hosts**` **va a rechazar la próxima conexión** y decir que la clave del host cambió. Eso es la corrección ocurriendo, no un ataque — y es su precio. En cada máquina que administra el equipo, borre la entrada antigua con `ssh-keygen -R <dirección del equipo>` y verifique la huella digital nueva en la primera conexión, leyéndola en la consola del equipo: es el único lugar donde no puede haber sido cambiada en el camino.

:::

Cuando las claves son del propio equipo, la línea es otra y no pide nada:

```
  [ ok ] the ssh host keys were generated on this box, not handed to it
```

### Lo mismo aparece al entrar al equipo

El informe del autotest de arranque se escribe en la consola, en el arranque. Un equipo en rack se alcanza por SSH, y nadie está mirando esa consola - entonces el equipo repite la advertencia en el banner, cada vez que alguien entra a la VTY, exactamente en los equipos en los que es cierta:

```
This box's ssh host keys were not generated on it:
    ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
    they came in with the system image, so every box installed from that
    medium answers with this same key and the private half of it is in the
    published download. This ssh session can be impersonated and your client
    will not object, because the fingerprint it pinned is the fingerprint it
    was handed.
regenerate them, in a shell on this box ('start shell'):
    rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
    ssh-keygen -A
    systemctl restart ssh

    every client that pinned the old fingerprint will then refuse to connect
    and report that the host key changed. That is this being fixed, not an
    attack, and it is the cost of fixing it.
```

En un equipo que generó sus propias claves el banner no dice nada al respecto. Y la respuesta se mide en cada login, no se recuerda del último arranque: después de regenerar, la advertencia desaparece en el login siguiente, sin necesidad de reiniciar el equipo.

Hay dos líneas vecinas más, que no quieren decir lo mismo:

* `[FAIL] no ssh host keys in /etc/ssh: sshd cannot start` — no existe ninguna clave. El SSH no arranca y el equipo solo es alcanzable por la consola; `ssh-keygen -A` seguido de `systemctl restart ssh` lo resuelve.
* `[warn] cannot tell where these ssh host keys were made` — el sistema de archivos no registra cuándo se creó cada archivo, así que no hay con qué comparar. No es un defecto y tampoco es un aval.

## El autotest de arranque dice que archivos de este equipo no son de la versión que informa

La primera línea del autotest de arranque, y la respuesta de `show version`, es la versión del equipo. Esa línea es una única frase sobre unos treinta archivos: el intérprete de comandos, el plugin del plano de datos, las utilidades, las unidades de servicio y los documentos instalados. Cuando la instalación termina, deja junto a la versión la lista de lo que puso en el equipo, con una suma de verificación para cada archivo. En cada arranque el autotest rehace esas sumas y compara.

Con todo en orden, es una sola línea:

```
  [ ok ] all 31 files of that build are the ones it shipped
```

Cuando algún archivo no coincide, el autotest dice cuáles:

```
  [FAIL] 1 file(s) on this box are not from 0.72.0 (beefcaf):
          usr/bin/prisma-routing-tune
```

Esto ocurre de tres maneras, y todas son comunes: alguien copió un archivo de otra versión al equipo (en general para probar una corrección, y después quedó), una instalación se detuvo a la mitad, o una actualización pasó por parte del equipo y no por el resto. En cualquiera de los tres casos el equipo sigue funcionando y sigue reenviando, y por eso la línea importa: sin ella, la versión informada se sigue leyendo como verdad, y todo diagnóstico a partir de ahí se hace contra las notas de otra versión.

La corrección es instalar de nuevo, completa, la versión que informa el equipo. La página **Llevar el equipo a una versión nueva** describe el procedimiento y lo que cuesta. Si fue usted quien puso el archivo allí a propósito, esa línea es el equipo recordándole que sigue allí.


:::info
**Los tres archivos de configuración nunca aparecen en esa lista.** `tune.env`, `vpp-base.conf` y `prisma-routing.conf` se escriben una única vez, en la primera instalación, y a partir de ahí son suyos: ni la actualización los reemplaza, ni el autotest opina sobre su contenido. Editar el `tune.env` es el archivo cumpliendo su función, no un defecto, y una verificación que se quejara de eso sería una verificación que nadie dejaría activada.

:::

Hay dos líneas vecinas más, y ninguna de las dos acusa al equipo de nada:

* `[warn] no /usr/share/prisma-routing/MANIFEST, so nothing checked that line`: la lista no está. Toda instalación deja una, así que o fue borrada, o la instalación no llegó al final. No se midió nada, que es distinto de que nada esté mal.
* `[warn] /usr/share/prisma-routing/MANIFEST names no files, so it checked nothing`: la lista está y está vacía. Misma lectura: no se comparó nada.

# Ver también

* [Operación y diagnóstico](/s/wiki/doc/operacion-y-diagnostico-iHMcBJQ91I) — la página que reúne este tema
