# Comenzar aquí

Esta página lo lleva de cero a un CGNAT traduciendo tráfico, en tres pasos. Si es su primera vez con el producto, siga el orden. Si ya sabe lo que quiere, la segunda tabla lo lleva directo al tema.


:::info
**En pocas palabras:** dimensione la máquina, instale la ISO y configure. Cada paso tiene su propia página.

:::

# Los tres pasos

| Paso | Página | Lo que responde |
|------|--------|-----------------|
| 1\. Dimensionar | [¿Cuánta máquina y cuántas IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg) | La máquina mínima, cuántas direcciones públicas y cuánto log, en una pantalla |
| 2\. Instalar | [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) · guías para [servidor físico](/s/wiki-es/doc/instalar-en-un-servidor-fisico-jOdoIEZ5f6) y [VM en Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os) | Cómo instala la ISO, qué pregunta y cómo automatizarlo |
| 3\. Configurar | [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ), después [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) | De la ISO al prompt, y del prompt al primer suscriptor traducido, con la pantalla que el equipo muestra en cada paso |

¿Prefiere partir de una configuración lista? Los [Ejemplos de configuración](/s/wiki-es/doc/ejemplos-de-configuracion-SlhWg3MICW) traen cada escenario completo, para copiar y ajustar.

¿Va a tener suscriptores PPPoE en el propio equipo? Siga [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB): del puerto de acceso al primer suscriptor autenticado en el RADIUS (el servidor que verifica usuario y contraseña).


:::info
**Antes de instalar, decida si el equipo va a ser administrado por la red.** Un equipo nuevo se configura en la consola. El dataplane (la parte que reenvía los paquetes) se queda con todas las placas que tiene.

Si va a acceder al equipo por `ssh` después del primer reboot, indique en la instalación cuál es la placa de gestión. Es la única que el dataplane no toma para sí. En un equipo de una sola placa, el dataplane se queda con esa placa de todos modos, y la dirección de gestión se va con ella.

:::

# Cuando necesite más profundidad

| Página | Lo que responde |
|--------|-----------------|
| [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) | Núcleos, memoria, buffers y el detalle de cada cuenta |
| [Ejecutar Prisma Routing en una máquina virtual](/s/wiki-es/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr) | Memoria, CPU, placas virtio, páginas de 1 GB, el agente de QEMU, apagar por la VTY y qué mide una medición en una VM |
| [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT) | Qué placa toma el equipo por sí solo y cómo elegir otra |
| [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) | Dónde cae al entrar, y quién puede cambiar qué |

# Ver también

* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): cuando ya esté en el aire
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF): `system upgrade`, y qué hacer antes del próximo reboot
* [Determinístico y BPA: conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl): por qué el mapeo es una cuenta y no una tabla
