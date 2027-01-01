# Servidor físico, paso 1: el hardware correcto

Lo que el servidor necesita para que Prisma Routing rinda bien. Si ya tiene el servidor, use esta página como checklist.

# Qué verificar

| Pieza | Recomendado | Mínimo aceptado |
|-------|-------------|-----------------|
| Procesador | Intel Xeon o AMD EPYC, 8 núcleos o más | cualquier x86 de 64 bits con **SSE4.2** |
| Memoria | **16 GB** o más | 6 GB            |
| Placa de red para el tráfico | Intel **X520**, **X710** o **E810**, o Mellanox **ConnectX-3**, a partir de la versión 0.164.0. La NVIDIA ConnectX-4 o más nueva debería funcionar, pero aún no se ha probado | cualquier placa que Debian 12 reconozca |
| Puerto de gestión | un puerto aparte (el de la placa madre sirve) | opcional        |
| Disco | SSD de 64 GB; dos, si quiere espejo | 40 GB           |
| Acceso remoto | IPMI, iDRAC o iLO | monitor y teclado |

# Por qué importa cada ítem

* **Núcleos:** Prisma reserva un núcleo entero para cada *worker*, que es la parte que reenvía los paquetes. Más núcleos, más workers, más tráfico.
* **Memoria:** las sesiones de CGNAT viven en la memoria. Por debajo de 6 GB el equipo enciende, pero no reenvía nada.
* **SSE4.2:** es un conjunto de instrucciones del procesador. Sin él el reenvío ni arranca. Cualquier servidor de los últimos diez años lo tiene.
* **Placa de red:** las placas de la lista tienen drivers maduros para el motor de reenvío de Prisma. Una placa de escritorio funciona, pero rinde menos.
* **Puerto de gestión:** Prisma toma para sí todos los puertos de tráfico. El puerto de gestión es el único que queda libre para que usted acceda al equipo por SSH.

El tamaño exacto para su número de suscriptores está en [¿Cuánta máquina y cuántas IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg)

# Próximo paso

[Paso 2: ajustar el BIOS](/s/wiki-es/doc/servidor-fisico-paso-2-ajustar-el-bios-u1BDoB0jmH)
