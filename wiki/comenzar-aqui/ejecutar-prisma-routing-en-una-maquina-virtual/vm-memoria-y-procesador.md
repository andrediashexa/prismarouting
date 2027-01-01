# VM: memoria y procesador

Esta página dice cuánta memoria y qué procesador darle a la VM, y qué ajusta el equipo solo cuando el procesador virtual no tiene páginas de 1 GB.

# Memoria y procesador

| Recurso | Qué solicitar | Qué pasa si falta |
|---------|---------------|-------------------|
| RAM     | **6 GB como mínimo, 8 GB recomendado** | Con 4 GB el equipo arranca en el perfil conservador, sin hugepages, y el dataplane no recibe ninguna placa: `show interface` solo muestra `local0` y no se reenvía nada |
| Instrucciones del procesador | **SSE4.2** (AVX2 se aprovecha cuando existe) | Sin SSE4.2 el dataplane muere al arrancar, en bucle. El autotest de arranque verifica el procesador **antes** de mirar el dataplane y dice qué falta |
| Páginas de 1 GB (`pdpe1gb`) | Deseable, no obligatorio | El equipo pasa solo a páginas de 2 MB (vea más abajo) |

Las **hugepages** son páginas grandes de memoria: el procesador trabaja menos para encontrar cada paquete. El dataplane guarda en ellas los paquetes y las sesiones.

Medido en una VM con 8 núcleos, después del segundo arranque, que es el que aplica el ajuste:

| RAM de la VM | Qué hace el equipo |
|--------------|--------------------|
| 4 GB         | Arranca, no reenvía |
| 6 GB         | Reenvía, con 1 GB de heap: caben unos 2,7 millones de sesiones |
| 8 GB         | Reenvía, con 2 GB de heap |


:::warning
**El primer arranque todavía no es el arranque definitivo.** Las hugepages y el aislamiento de núcleos vienen de la línea de comandos del kernel, así que solo valen a partir del arranque siguiente. Una VM evaluada en el primer arranque está en el perfil conservador y no dice nada sobre lo que hace el equipo.

:::

## El modelo de procesador importa

El modelo genérico `qemu64` de QEMU no tiene SSE4.2. Asigne a la VM el procesador del anfitrión, o un modelo que tenga SSE4.2.

# Procesador sin páginas de 1 GB

Muchos modelos de procesador virtual no exponen páginas de 1 GB. Es el caso del modelo predeterminado de una VM en Proxmox. El equipo lo detecta en el arranque y ajusta tres cosas:

| Qué ajusta | Por qué |
|------------|---------|
| Reserva las hugepages en páginas de **2 MB** en lugar de 1 GB | Pedir páginas de 1 GB a un procesador que no las tiene no reserva nada, en silencio |
| Mantiene el número de páginas que calculó, incluso contra el ajuste que el paquete del dataplane trae de fábrica | Ese ajuste, en un equipo de 2 MB, reduciría la reserva después del arranque y el dataplane no arrancaría |
| Direcciona la placa por dirección física | En un equipo de 2 MB es el único modo en que el dataplane puede usar la placa |

No hay nada que configurar. Desde la versión 0.120 una VM sin páginas de 1 GB arranca y reenvía. Antes de eso arrancaba sin dataplane.

# Próximo paso

[VM: placas de red virtuales](/s/wiki-es/doc/vm-placas-de-red-virtuales-azSZynO48E)
