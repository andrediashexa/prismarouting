# La placa del dataplane: cuál reclama el equipo y cómo elegir

Esta página es para quien tiene un equipo con más de una placa de red, o necesita guardar una de ellas para Linux. Explica qué placa toma el dataplane, cómo verificarlo y cómo cambiarlo. Un equipo recién instalado ya reenvía sin que usted toque nada aquí.

El **dataplane** es la parte del equipo que reenvía los paquetes de los suscriptores. Para eso necesita "reclamar" placas: quitarle la placa a Linux y pasar a usarla solo.


:::info
**La regla, en una frase:** el dataplane reclama todas las placas PCI que tiene el equipo, excepto una reservada para Linux, y nunca la última.

:::

# Cómo funciona la regla

* **La reserva no es un ajuste nuevo.** Es la red de gestión que el instalador ya preguntó, leída de vuelta del archivo que él mismo escribió. ¿Quiere guardar una placa para Linux? Dígalo en la instalación, y en ningún otro lugar después.
* **"Nunca la última"** resuelve el caso más común: la máquina virtual de una sola placa. Allí la reserva se ignora y el dataplane se queda con la placa. Sin esta regla, el equipo quedaría instalado, correcto y sin reenviar nada.
* **Una placa ilegible no se reclama.** Si el equipo no logra leer completos la dirección, la MAC y el gateway de una placa, no la entrega. Una dirección que no sabe leer es una dirección que no sabría devolver.

# Guía de páginas

| Página | Lo que responde |
|--------|-----------------|
| [Verificar qué placa tomó el dataplane](/s/wiki-es/doc/verificar-que-placa-tomo-el-dataplane-EOSYYL2f66) | Cómo leer `show hardware` y qué dice en cada tipo de equipo |
| [Elegir la placa del dataplane](/s/wiki-es/doc/elegir-la-placa-del-dataplane-vHXdKt1bXk) | El override `system` > `dataplane`, los rechazos y lo que avisa el `commit` |
| [Equipo de una sola placa: la gestión se va con ella](/s/wiki-es/doc/equipo-de-una-sola-placa-la-gestion-se-va-con-ella-2TOdgMPtAT) | Cómo el equipo sigue alcanzable cuando la única placa pasa al dataplane |
| [Placa sin driver en DPDK](/s/wiki-es/doc/placa-sin-driver-en-dpdk-GLptdBKSMQ) | Qué significan los avisos `NOT LOADED BY DPDK` y `NOT IN THE DATAPLANE (VPP)` |

# Cómo saber si salió bien

* `show hardware` lista las placas que reclamó el dataplane, y la de gestión no está entre ellas.
* En un equipo de una sola placa, el equipo sigue alcanzable después del reinicio que entrega la placa al dataplane.

# Ver también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): el camino de la ISO al primer CGNAT
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): cuántas placas necesita la máquina
* [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X): cuando la gestión no puede quedar en la red principal
