# Reglas: murió un disco debajo del espejo de los registros

Esta página es para equipos instalados con los registros espejados en dos discos. Explica qué pasa cuando muere un disco y cómo devolver el disco nuevo al **espejo** (el arreglo que graba lo mismo en los dos discos).

# El síntoma

La muerte de un disco **no tira nada**: el volumen sigue montado, la grabación sigue, el equipo sigue reenviando. Solo el autotest avisa, y avisa en cada arranque:

```
  [FAIL] the records mirror is DEGRADED: 1 of 2 disks (vda3)
```


:::warning
**Esto pide una visita al sitio, aunque el equipo funcione.** Lo que queda es una sola copia, y la próxima falla pierde el año entero de registros.

:::

Para verificar sin esperar al próximo arranque:

```
cat /proc/mdstat
```

| Lo que aparece | Qué significa |
|----------------|---------------|
| `[2/2] [UU]`   | los dos discos |
| `[2/1] [U_]`   | uno solo      |

# La corrección


1. Cambie el disco.
2. Particione el disco nuevo y devuelva la partición al arreglo:

   ```
   printf 'label: gpt\n,,R\n' | sfdisk --wipe=always /dev/<disco novo>
   mdadm --add /dev/md0 /dev/<disco novo>1
   ```
3. La copia vuelve a empezar sola, y el autotest pasa a decir `REBUILDING` con el porcentaje. Es la corrección en curso, no un defecto.

# Cómo saber si salió bien

Cuando la copia termina, el autotest vuelve a `[ ok ] records mirrored on 2 disks`, y `cat /proc/mdstat` muestra `[2/2] [UU]`.


:::info
**¿Murió el disco del sistema, y no el del espejo?** El equipo no arranca solo: es reinstalación. Los registros del disco sobreviviente siguen siendo legibles en otra máquina. Monte su partición en cualquier Linux con `mdadm --assemble --run /dev/md0 /dev/<partição>` y luego `mount /dev/md0 /mnt`. No se pierde nada por no tener el otro disco.

:::

# Próximo paso

[Reglas: claves SSH que no nacieron en el equipo](/s/wiki-es/doc/reglas-claves-ssh-que-no-nacieron-en-el-equipo-lXP2wgecY3)
