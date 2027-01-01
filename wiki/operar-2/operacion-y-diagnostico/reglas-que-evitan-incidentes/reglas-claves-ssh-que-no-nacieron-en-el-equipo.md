# Reglas: claves SSH que no nacieron en el equipo

Esta página explica el `[FAIL]` del autotest sobre las claves de host del SSH, por qué es una falla de seguridad y cómo generar claves nuevas.

# Qué verifica el autotest

La **clave de host** es la identidad del equipo en SSH: su cliente guarda la huella digital de ella y se queja si cambia.

En cada arranque, el autotest compara las claves de host del SSH con el sistema de archivos en el que están guardadas. Un archivo no puede tener contenido más antiguo que el propio archivo. Si las claves son más antiguas que el sistema de archivos, no nacieron en este equipo: vinieron listas, dentro de la imagen del sistema. En ese caso, el autotest avisa como falla:

```
  [FAIL] the ssh host keys were not generated on this box
```

# Por qué importa

Una clave de host que vino lista de afuera es la misma en todo equipo instalado desde ese medio, y su mitad privada está dondequiera que esté el medio. Quien tenga esa mitad puede hacerse pasar por este equipo en una sesión SSH, **y el cliente de quien administra no se queja**: la huella digital que guardó es exactamente la que recibió.

# El mismo aviso al entrar al equipo

A un equipo en rack se llega por SSH, y nadie está mirando la consola en el arranque. Por eso el equipo repite el aviso en el banner, cada vez que alguien entra a la VTY, justo en los equipos en los que es verdad:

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

La respuesta se mide en cada login, no se recuerda del último arranque.

# La corrección


1. Genere las claves del propio equipo. En la consola:

   ```
   rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
   ssh-keygen -A
   systemctl restart ssh
   ```
2. En cada máquina que administra el equipo, borre la entrada antigua con `ssh-keygen -R <endereço da caixa>`.
3. En la primera conexión, verifique la huella digital nueva leyéndola en la consola del equipo: es el único lugar donde no puede haber sido cambiada en el camino.


:::warning
**Después de esto, toda máquina que ya tenía este equipo en el** `**known_hosts**` **va a rechazar la próxima conexión** y decir que la clave del host cambió. Es la corrección en curso, no un ataque, y es su precio.

:::

# Cómo saber si salió bien

El aviso desaparece del banner en el login siguiente, sin necesidad de reiniciar el equipo. En el próximo arranque, el autotest dice:

```
  [ ok ] the ssh host keys were generated on this box, not handed to it
```

# Líneas vecinas, con otro significado

| Línea | Qué significa | Qué hacer |
|-------|---------------|-----------|
| `[FAIL] no ssh host keys in /etc/ssh: sshd cannot start` | no existe ninguna clave. El SSH no arranca, y el equipo solo es alcanzable por la consola | `ssh-keygen -A` seguido de `systemctl restart ssh` |
| `[warn] cannot tell where these ssh host keys were made` | el sistema de archivos no registra cuándo se creó cada archivo, así que no hay con qué comparar | nada: no es un defecto, y tampoco es un aval |

# Próximo paso

[Reglas: archivos que no son de la versión informada](/s/wiki-es/doc/reglas-archivos-que-no-son-de-la-version-informada-pCfqlh6i9n)
