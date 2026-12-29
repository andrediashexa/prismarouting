# Servidor físico, paso 2: ajustar el BIOS

Algunas opciones del BIOS hacen mucha diferencia en el rendimiento de un router. Esta página dice cuáles cambiar y por qué, en lenguaje directo.


:::info
**En pocas palabras:** active la virtualización de E/S (VT-d), ponga el perfil de energía en rendimiento máximo y desactive el ahorro de energía profundo.

:::

# Qué cambiar

Los nombres varían entre fabricantes; busque el más parecido.

| Opción | Déjela | Por qué, en una frase |
|--------|--------|-----------------------|
| **VT-d** (Intel) o **IOMMU / AMD-Vi** (AMD) | activada | permite entregar la placa de red a Prisma de forma segura |
| **Perfil de energía** (*Power Profile*, *System Profile*) | **Performance** | el procesador queda siempre a velocidad máxima |
| **C-states** (C3, C6) y **C1E** | desactivados | el procesador no "dormita" entre un paquete y otro |
| **Turbo Boost** | activado | los núcleos corren lo más rápido que el servidor aguanta |
| **Hyper-Threading** | activado | Prisma sabe usar y separar los núcleos lógicos |
| **Sub-NUMA Clustering** o **NPS** | desactivado (1 por procesador) | evita dividir la memoria en pedazos pequeños |
| **SR-IOV** | activado solo si lo va a usar | solo sirve para dividir una placa entre VMs |

# Dos términos explicados

**C-states** son modos de ahorro de energía: cuando el procesador queda ocioso por un instante, "duerme". Despertar lleva algunos microsegundos, y en un router eso aparece como paquetes perdidos cuando llega una ráfaga de tráfico.

**VT-d / IOMMU** es un recurso que controla lo que cada placa puede alcanzar en la memoria. Con él activado, Prisma usa el modo más seguro de manejar la placa de red. Sin él, el equipo sigue funcionando con la mayoría de las placas, pero sin esa protección.

# Próximo paso

[Paso 3: dónde poner la placa de red](/s/wiki-es/doc/servidor-fisico-paso-3-donde-poner-la-placa-de-red-Cb17aMOIWD)
