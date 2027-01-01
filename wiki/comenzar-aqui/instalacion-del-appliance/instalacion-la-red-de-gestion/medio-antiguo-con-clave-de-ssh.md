# Medio antiguo con clave de SSH

Esta página explica el aviso que da la instalación cuando el medio trae claves de host de SSH. Las **claves de host** son lo que identifica al equipo ante quien se conecta por SSH: deben ser únicas por equipo.

# El problema de los medios antiguos

Medios antiguos de este producto venían con las claves de host de SSH ya listas dentro de la imagen. Todo equipo instalado con uno de esos medios respondía con la misma clave, y su mitad privada está en el propio medio.

# Lo que hace la instalación

Esas claves no van al disco: la instalación borra lo que vino en el medio y genera un par nuevo, propio de este equipo. Cuando el medio trae claves, lo dice en la consola:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```

Un medio nuevo no trae ninguna clave, y en ese caso la instalación no dice nada de esto.


:::warning
**El equipo recién instalado está limpio; el aviso es sobre el medio.** Los otros equipos que se instalaron con ese mismo medio siguen respondiendo con esa clave hasta que alguien genere claves nuevas en cada uno. El procedimiento, y lo que le cuesta a quien administra, están en [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I), en la sección sobre el autotest que dice que las claves SSH no se generaron en el equipo.

:::

# Ver también

* Vuelva a [Instalación: la red de gestión](/s/wiki-es/doc/instalacion-la-red-de-gestion-1ZyoZ15vyW)
