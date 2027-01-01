# Dimensionamiento y requisitos

Esta página dice cuánta máquina y cuántas direcciones públicas exige su caso. Léala antes de comprar hardware o de cerrar el bloque IPv4. Si solo quiere la cuenta rápida (la máquina mínima, las direcciones y el log), vea [¿Cuánta máquina y cuántas IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg). Aquí está el detalle, con núcleos, memoria y buffers.


:::info
**En pocas palabras:** 6 GB de RAM es el piso de un equipo que reenvía (16 GB si recibe la tabla BGP completa), la CPU necesita SSE4.2, una placa de red alcanza y el disco necesita 8 GB de raíz más el volumen de log.

:::

# Requisitos de máquina

| Recurso | Mínimo | Por qué |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | Con menos, el equipo arranca y no reenvía: medido con 4 GB, el dataplane queda sin ninguna placa |
| CPU     | **SSE4.2** | El binario del VPP (el motor de reenvío) asume SSE4.2 y usa AVX cuando existe |
| Placas de red | **1**  | Una alcanza: el equipo entrega esa placa al dataplane y la dirección de gestión se va con ella. Dos es el formato de un appliance en el rack |
| Disco   | **raíz de 8 GB, más el volumen de log** | El instalador nunca deja la raíz con menos de 8 GB. El volumen de log tiene 30 GB por defecto y puede ser menor (vea [Direcciones públicas, volumen de log y el segmento de contadores](/s/wiki-es/doc/direcciones-publicas-volumen-de-log-y-el-segmento-de-contadores-16goPreSnQ)) |


:::warning
**Una CPU sin SSE4.2 no es un problema lento, es un problema mudo.** El VPP muere con `SIGILL` en milisegundos y, con `Restart=always`, el síntoma se vuelve un ciclo de reinicios que no dice nada de la causa. Por eso el self-test de arranque revisa el conjunto de instrucciones **antes** de mirar el VPP.

:::

## Cuánta RAM, medido

Medido durante la validación: con 2 GB la ISO reporta `Out of memory: Killed process (vpp)` con el VPP ocupando apenas **19 MB residentes**. No era el glotón, era la víctima elegida. Instalado en disco el consumo baja, porque no hay la superposición en RAM, pero el piso de un equipo que reenvía es 6 GB.

Medido en una VM con 8 núcleos, después del reboot que aplica el ajuste:

| RAM | Qué hace el equipo |
|-----|--------------------|
| 4 GB | Arranca en el perfil conservador, sin hugepages (las páginas grandes de memoria del dataplane): el dataplane no recibe placa y **no reenvía nada** |
| 6 GB | Reenvía, con 1 GB de heap: caben unos 2,7 millones de sesiones |
| 8 GB | Reenvía, con 2 GB de heap |

Hasta la versión 0.128 una VM de 6 GB no arrancaba el VPP. Desde la 0.129 sí arranca.

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [Direcciones públicas, volumen de log y el segmento de contadores](/s/wiki-es/doc/direcciones-publicas-volumen-de-log-y-el-segmento-de-contadores-16goPreSnQ) | La cuenta de las direcciones públicas, el volumen de log y el segmento de contadores |
| [Núcleos y memoria: lo que usa el dataplane](/s/wiki-es/doc/nucleos-y-memoria-lo-que-usa-el-dataplane-qU0EygjW10) | Los núcleos y la memoria del dataplane, por estructura |
| [Cuántas placas de red](/s/wiki-es/doc/cuantas-placas-de-red-gvt2RZYt2E) | Una o dos placas, y qué cambia en la gestión |
| [Colas y MTU que el equipo lee de la placa](/s/wiki-es/doc/colas-y-mtu-que-el-equipo-lee-de-la-placa-GdCIM8RGvR) | Qué dice el informe de arranque sobre las colas y la MTU de cada placa |
| [IOMMU: con o sin, y qué cambia](/s/wiki-es/doc/iommu-con-o-sin-y-que-cambia-qkrkxzpqPh) | Qué driver recibe la placa, y qué hacer cuando falla la entrega |
| [El kernel y el hardware que reconoce](/s/wiki-es/doc/el-kernel-y-el-hardware-que-reconoce-tf8g4W087m) | Qué trae el kernel del equipo y cómo se actualiza |
| [Memoria para la tabla BGP completa](/s/wiki-es/doc/memoria-para-la-tabla-bgp-completa-ptqt1OejlO) | Cuánta RAM de más pide el enrutamiento con la tabla llena |

# Cómo saber si salió bien

Después de instalar, mire la consola:

* El self-test reporta RAM, conjunto de instrucciones, VPP, contadores de reinicio, estado del tuning, FRR y pools configurados.
* También revisa **los núcleos**: si el dataplane está en los núcleos que nombra su plan y si el kernel está aislando esos núcleos. Y dice cuántos quedaron para el plano de control.
* **Distingue aviso de falla** y siempre sale con código cero, porque un diagnóstico no puede tumbar el arranque.
* El contador de reinicios importa más de lo que parece. Un servicio en ciclo puede estar "activo" en el instante en que usted mira, y solo `NRestarts` cuenta la historia.


:::success
Self-test diciendo listo, sin aviso de instrucción ausente y sin contador de reinicios subiendo: la máquina está dimensionada para lo que usted le pidió.

:::

# Ver también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): la configuración después de que el hardware está bien
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): dónde se eligen el `block-size` y el modo
* [Ampliar capacidad sin tumbar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX): cuando la cuenta de arriba cambie
