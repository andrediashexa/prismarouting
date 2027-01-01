# Instalación: la red de gestión

Esta página explica cómo la instalación configura la red de gestión (la placa y la dirección por las que usted administra el equipo) y qué avisa sobre un medio antiguo. Forma parte de [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM).

**Un appliance que no se puede alcanzar después de reiniciar no es un appliance.** Por eso el instalador pregunta, junto con las otras preguntas y antes de cualquier escritura, **en qué placa** se gestiona el equipo y **cómo se le asigna la dirección**.


:::info
**En pocas palabras:** el valor predeterminado es `none`, y el equipo nuevo se configura en la consola. Responda una placa solo si al equipo se va a llegar por la red después del reinicio: esa placa pasa a ser la única que el dataplane (la parte que reenvía los paquetes) no toma para sí.

:::

# Guía

| Página | Qué responde |
|--------|--------------|
| [Responder la placa y la dirección de gestión](/s/wiki-es/doc/responder-la-placa-y-la-direccion-de-gestion-jGPcykQ5ZY) | La lista de placas, la dirección, el gateway y los valores predeterminados |
| [Responder none: quién se queda con las placas](/s/wiki-es/doc/responder-none-quien-se-queda-con-las-placas-pJENZDUlp5) | Qué decide `none`, y cómo guardar una placa para Linux después |
| [Lo que dice el autotest sobre la gestión](/s/wiki-es/doc/lo-que-dice-el-autotest-sobre-la-gestion-ZCqkQMZ6mP) | Cada línea del autotest de arranque sobre la red de gestión |
| [Medio antiguo con clave de SSH](/s/wiki-es/doc/medio-antiguo-con-clave-de-ssh-mOclveXqK5) | El aviso de claves de host en el medio, y qué significa |

# Cómo saber si salió bien

En el primer arranque sin el medio, el autotest muestra `[ ok ] managed on <placa>` con la dirección y la ruta debajo, o `[info] no management network was asked for at install time` si usted respondió `none`.

# Ver también

* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM): la página que reúne este tema
* [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT): qué placa toma el equipo por sí solo
