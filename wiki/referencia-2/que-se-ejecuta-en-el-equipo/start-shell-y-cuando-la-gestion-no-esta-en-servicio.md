# start shell y cuando la gestión no está en servicio

Esta página dice dónde cae el `start shell`, adónde va el inicio de sesión cuando el contenedor de gestión no está en servicio, y cómo volver a las unidades antiguas de systemd.


:::info
**En pocas palabras:** el `start shell` abre un shell **en el sistema**, solo para `root` y `prisma-admin`. Si el contenedor de gestión cae, el inicio de sesión cae en la VTY del sistema y el equipo sigue accesible.

:::

# `start shell`

|     |     |
|-----|-----|
| Dónde cae | **En el sistema**, nunca dentro de un contenedor. Quien abre el shell es el proceso que retiene su terminal, no la VTY |
| Quién puede | `root` y las cuentas del grupo `prisma-admin`. La VTY verifica el rol, y el sistema lo vuelve a verificar por sus propios grupos antes de abrirlo; cualquier otra cuenta se rechaza por el nombre del rol |
| Cómo se vuelve | `exit` en el shell vuelve a la VTY, con la configuración candidata intacta |

# Cuando el plano de gestión no está en servicio

Un equipo cuyo contenedor de gestión cayó **sigue accesible**: el inicio de sesión cae en la VTY del propio sistema, como antes de la versión 0.138. Lo mismo pasa cuando el servicio de puertas no está corriendo.

| Situación | Dónde cae el inicio de sesión |
|-----------|-------------------------------|
| Normal    | En la VTY del contenedor de gestión, como su propia cuenta |
| Contenedor de gestión detenido, o servicio de puertas fuera de servicio | En la VTY del sistema         |
| Existe el archivo `/etc/prisma-routing/vty-on-host` | En la VTY del sistema, siempre |

Para devolver los inicios de sesión de un equipo a la VTY del sistema, en un shell del sistema:

```
touch /etc/prisma-routing/vty-on-host
```

Borrar el archivo devuelve los inicios de sesión al contenedor de gestión en el siguiente inicio de sesión.

# Volver a las unidades de systemd

Los contenedores reemplazan a las unidades `vpp.service` y `frr.service`, que siguen instaladas. Las tres no pueden correr juntas, porque usan las mismas placas, las mismas hugepages y los mismos sockets.


:::warning
Los dos comandos de abajo detienen el dataplane: el reenvío se detiene y se descartan el bloque de puertos y las sesiones de todos los suscriptores. Hágalo en una ventana.

:::

El camino de vuelta son dos comandos, en un shell del sistema:

```
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

Un equipo que volvió a las unidades sigue respondiendo por la placa que retiene el dataplane, la configuración guardada se sigue aplicando en el arranque, y el autotest deja de hablar de contenedores.

# Próximo paso

* [El kernel del equipo](/s/wiki-es/doc/el-kernel-del-equipo-3lpNceuQ0Z)
