# Memoria por rol

Esta página muestra cómo se reparte la RAM del equipo entre el dataplane y el plano de control, y cómo cambiar ese reparto en `system` > `memory`.

# Los dos lados de la RAM

* Las **hugepages** (páginas grandes de memoria, reservadas en el arranque) son del dataplane: la memoria del CGNAT (sesiones y suscriptores), los buffers de paquetes y un margen.
* El **resto** es del plano de control: el sistema, el enrutamiento, el SSH, la VTY y los contenedores.

Una hugepage nunca se devuelve a nadie. Entonces lo que el plano de control tiene garantizado es exactamente la RAM que no se volvió hugepage.

# Los comandos

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Comando | Qué hace | Sin él |
|---------|----------|--------|
| `system memory control-plane <GB>` | La RAM que mantiene el plano de control, fuera de las hugepages | Un cuarto de la RAM, como mínimo 2 GB |
| `system memory buffers <n>` | Cuántos buffers de paquetes por nodo NUMA (cada parte de la máquina con sus núcleos y su memoria) | 16384 por worker |
| `nat cgnat memory <GB>` | La memoria de las sesiones y de los suscriptores del CGNAT | Calculada según la meta de suscriptores |

Una tabla BGP completa ocupa unos 840 MB en el bgpd y unos 550 MB en el zebra, medidos. Un equipo que recibe dos tablas completas y además atiende consultas quiere más que el valor por defecto en una máquina pequeña. Si la suma pedida supera lo que da la RAM, el arranque limita las hugepages y lo dice en el informe.


:::info
El cambio vale en el arranque siguiente, porque las hugepages se reservan en la línea de comandos del kernel.

:::

# Cómo saber si salió bien

`show system memory` muestra lado a lado lo configurado y lo que tiene este arranque:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

# Próximo paso

[El archivo de ajuste tune.env](/s/wiki-es/doc/el-archivo-de-ajuste-tuneenv-de3Kk0daVc)
