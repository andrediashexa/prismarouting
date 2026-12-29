# Comenzar aquí

De cero a un CGNAT traduciendo tráfico, en tres pasos. Si es su primera vez con el producto, siga el orden; si ya sabe lo que quiere, la segunda tabla lleva directo al tema.

| Paso | Página | Responde |
|------|--------|----------|
| 1\. Dimensionar | [¿Cuánta máquina y cuántas IP necesito?](/s/wiki/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg) | La máquina mínima, cuántas direcciones públicas y cuánto log, en una pantalla |
| 2\. Instalar | [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM) · guías para [servidor físico](/s/wiki-es/doc/instalar-en-un-servidor-fisico-jOdoIEZ5f6) y [VM de Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os) | Cómo instala la ISO, qué pregunta y cómo automatizarlo |
| 3\. Configurar | [Primeros pasos](/s/wiki/doc/primeros-pasos-1atRsTUyKZ), después [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) | De la ISO al prompt, y del prompt al primer suscriptor traducido, con la pantalla que el equipo muestra en cada paso |

¿Prefiere partir de una configuración lista? Los [Ejemplos de configuración](/s/wiki/doc/ejemplos-de-configuracion-SlhWg3MICW) traen cada escenario completo, para copiar y ajustar.

Con suscriptores PPPoE en el propio equipo: [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB), del puerto de acceso al primer suscriptor autenticado en el RADIUS.

## Cuando necesite más profundidad

| Página | Responde |
|--------|----------|
| [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) | Núcleos, memoria, buffers y el detalle de cada cuenta |
| [Ejecutar Prisma Routing en una máquina virtual](/s/wiki/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr) | Memoria, CPU, placas virtio, páginas de 1 GB, el agente de QEMU, apagar por la VTY y qué mide una medición en una VM |
| [La placa del dataplane](/s/wiki/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT) | Qué placa toma el equipo por sí solo y cómo elegir otra |
| [Acceso, login y roles](/s/wiki/doc/acceso-login-y-roles-ZiA9s69LH4) | Dónde cae al entrar, y quién puede cambiar qué |


:::info
**Antes de instalar, decida si el equipo va a ser administrado por la red.** Un equipo nuevo se configura en la consola, y el dataplane se queda con todas las placas que tiene. Si debe ser alcanzado por `ssh` después del primer reboot, responda en la instalación la placa de gestión: es la única que el dataplane no reclama. Un equipo de una sola placa entrega esa placa al dataplane de todos modos, y la dirección de gestión se va con ella.

:::

# Ver también

* [Recetas del día a día](/s/wiki/doc/recetas-del-dia-a-dia-maiZboGbqY) — cuando ya esté en el aire
* [Llevar el equipo a una versión nueva](/s/wiki/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — `system upgrade`, y qué hacer antes del próximo reboot
* [Determinístico y BPA — conceptos y mapeo](/s/wiki/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — por qué el mapeo es una cuenta y no una tabla
