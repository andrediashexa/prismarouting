# Dataplane, enrutamiento y gestión: los contenedores principales

Esta página describe los tres contenedores principales del equipo: qué guarda cada uno, qué red usa y qué comparte con el sistema.


:::info
**En pocas palabras:** el dataplane y el enrutamiento usan la red del propio sistema, porque necesitan ver las placas. La gestión (la VTY) no tiene ninguna red además del backplane: por eso `ping` y `traceroute` salen por el sistema.

:::

# Dataplane

|     |     |
|-----|-----|
| Qué guarda | VPP, DPDK y el CGNAT: las placas tomadas, los pools, las sesiones y los bloques de puertos de cada suscriptor |
| Red | La del propio sistema: las placas del dataplane se reflejan en Linux con el mismo nombre, y el enrutamiento necesita verlas |
| Qué comparte con el sistema | Las **hugepages** (páginas grandes de memoria, que le ahorran trabajo al procesador), la configuración del dataplane (solo lectura), el socket de su línea de comandos y el directorio de logs `/var/log/prisma-routing` |
| Privilegios | No corre privilegiado: recibe solo las capacidades que se midieron como necesarias, y el nodo de dispositivo de la placa que eligió el arranque |
| Cuando se detiene | Cierra en el log de retención los bloques que está reteniendo **antes** de que VPP reciba la señal de detención; el plazo de detención es de 30 segundos |
| Cuando se rinde | Después de cinco intentos el contenedor queda detenido. El equipo le devuelve las placas a Linux y graba el motivo en `/var/log/prisma-routing/why-the-dataplane-stopped`, que sobrevive a un reboot |

# Enrutamiento (FRR)

|     |     |
|-----|-----|
| Qué guarda | Los daemons de FRR: BGP, OSPF, IS-IS, BFD, rutas estáticas |
| Red | La del propio sistema, por el mismo motivo: FRR enruta por las interfaces que el dataplane refleja en Linux |
| Qué comparte con el sistema | `/etc/frr`, la configuración de enrutamiento, y el directorio de los sockets de FRR; y, para el SNMP de los protocolos de enrutamiento, el socket del agente SNMP y su configuración, solo de lectura |
| Reinicio | Vuelve solo si cae, a menos que alguien lo haya detenido |

# Plano de gestión (la VTY)

|     |     |
|-----|-----|
| Qué guarda | La VTY `prismash` y los clientes que usa para hablar con el dataplane y con FRR. No corre ningún daemon, salvo el servidor de la [API de gestión](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) cuando está activada (`api enabled yes`); el sistema la expone en la dirección de gestión y reenvía las conexiones por el backplane |
| Red | **Ninguna**, además de un único enlace al [backplane](/s/wiki-es/doc/el-backplane-la-red-interna-1280008-KQBMWYNPJv), en 128.0.0.2. No alcanza internet ni la red de gestión |
| Qué comparte con el sistema | La configuración del equipo y sus revisiones (`/etc/prisma-routing`), los sockets del dataplane y de FRR, `/var/log/prisma-routing`, y las cuentas del sistema, **solo de lectura** |
| Qué lee del sistema | Placas, bus PCI, procesadores, memoria, rutas y el archivo de ajuste del dataplane, todo **solo de lectura**. Por eso `show hardware`, `show interface` y `show system cpu` responden ahí lo mismo que en el sistema |
| Cómo entra usted | Cada inicio de sesión cae ahí **como su propia cuenta**, con el mismo rol que tendría en el sistema: una cuenta de solo lectura sigue siendo de solo lectura |

## Lo que corre en el sistema, no en el contenedor

* `ping`, `traceroute` y `mtr` escritos en la VTY salen por el sistema, porque la red del contenedor termina en el backplane.
* `install`, `system upgrade` y `system dataplane restart` también corren en el sistema, con la VTY del sistema en su terminal.

# Próximo paso

* [Registros y PPPoE: los contenedores auxiliares](/s/wiki-es/doc/registros-y-pppoe-los-contenedores-auxiliares-27wEhE7GrQ)
