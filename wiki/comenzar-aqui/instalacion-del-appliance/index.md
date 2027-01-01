# Instalación del appliance

Esta página explica cómo la ISO instala Prisma Routing en un disco, qué pregunta y cómo automatizarlo. La ISO es un **medio de instalación**, no un appliance para uso directo: arranca sin ninguna credencial, ejecuta el producto para inspección y ofrece un comando que la convierte en una máquina con dueño.


:::info
**¿Dónde va a funcionar el equipo?** Antes de instalar, siga la guía de su caso, en pasos cortos: [¿Servidor físico o máquina virtual?](/s/wiki-es/doc/servidor-fisico-o-maquina-virtual-07Hi44MHHf) · [Instalar en un servidor físico](/s/wiki-es/doc/instalar-en-un-servidor-fisico-jOdoIEZ5f6) · [Instalar en una VM de Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os)

:::


:::info
**En pocas palabras:** descargue la ISO de `latest/` y verifique el `sha256`, arranque desde ella, escriba `install`, responda las preguntas y confirme con la palabra `yes`. No se escribe ningún byte antes de que **todas** las respuestas estén reunidas y sean válidas.

:::

# Guía

| Página | Qué responde |
|--------|--------------|
| [Descargar la ISO y verificarla](/s/wiki-es/doc/descargar-la-iso-y-verificarla-PzHWIniJv4) | Dónde está la ISO, la diferencia entre ISO y paquete de actualización, y cómo verificarla |
| [El comando install y la elección del disco](/s/wiki-es/doc/el-comando-install-y-la-eleccion-del-disco-LckAaeHwQC) | El arranque desde el medio, la consola, la lista de discos y la confirmación |
| [Lo que pregunta el instalador](/s/wiki-es/doc/lo-que-pregunta-el-instalador-7aqVcne8ue) | Cada pregunta, y cuándo se rechaza la respuesta |
| [Instalación: la red de gestión](/s/wiki-es/doc/instalacion-la-red-de-gestion-1ZyoZ15vyW) | La red de gestión y el aviso del medio antiguo |
| [Instalación: registros, espejo en dos discos e instalación desatendida](/s/wiki-es/doc/instalacion-registros-espejo-en-dos-discos-e-instalacion-desatendida-KSpTqspkA2) | El volumen de log, el espejo y la instalación sin preguntas |
| [Verificar el primer arranque](/s/wiki-es/doc/verificar-el-primer-arranque-Arfvj2zu4p) | Las líneas del self-test que indican que la instalación es válida |

# Cómo saber si salió bien

Después del primer arranque sin el medio, el self-test no muestra ninguna línea `[FAIL]`, muestra `binary API registered, so pools can be configured`, y `show version` responde. El detalle de cada línea está en [Verificar el primer arranque](/s/wiki-es/doc/verificar-el-primer-arranque-Arfvj2zu4p).

# Ver también

* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4): dónde cae usted al entrar, y quién puede hacer qué
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): la máquina y el disco antes de instalar
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF): después de instalado
