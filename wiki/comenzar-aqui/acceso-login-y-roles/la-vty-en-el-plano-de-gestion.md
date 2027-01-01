# La VTY en el plano de gestión

Esta página explica dónde se ejecuta la VTY en un equipo instalado y qué cambia eso para quien administra. En resumen: no cambia nada de lo que usted escribe.

# Contenedores del equipo

El equipo instalado se ejecuta en contenedores (entornos aislados dentro del mismo sistema):

* el dataplane;
* el enrutamiento;
* el exportador de registros del CGNAT;
* el **plano de gestión**, donde se ejecuta la VTY;
* en un equipo con PPPoE configurado, uno más, el de PPPoE.

# Cómo llega un login a la VTY

Un login cae en el plano de gestión **como él mismo**, con el mismo usuario y los mismos grupos que tiene en el sistema. Así, el rol que lee la VTY es el de la cuenta, y una cuenta de solo lectura dentro del contenedor puede exactamente lo que podría fuera de él.

Vea quién pide qué cuando la VTY necesita cambiar algo del sistema:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant O as Usted (su cuenta)
    participant V as VTY (plano de gestión)
    participant S as Sistema del equipo
    O->>V: Login por consola o SSH, con sus grupos
    O->>V: Cree la cuenta netadm
    V->>S: Este pedido es de esta cuenta, ¿se puede ejecutar?
    S->>S: Verifica quién lo pide, por el kernel
    S-->>V: Ejecutado (o rechazado)
    V-->>O: Muestra el resultado
```

Lo que la VTY hace en el sistema (crear cuentas, tocar el SSH, el SNMP y los resolvedores DNS, ajustar el lado Linux de una interfaz, reiniciar el equipo) se lo pide al sistema. El sistema verifica quién lo está pidiendo mediante el propio kernel y solo lo ejecuta para `root`. Es la misma regla de cuando la VTY ejecutaba esos comandos ella misma: cambió dónde se ejecuta el comando, no quién puede.

# Lo que cambia en la práctica

* **Si el contenedor de gestión no está en ejecución, la VTY se ejecuta directamente en el sistema**, como antes. Un equipo con ese contenedor detenido sigue siendo alcanzable.
* `install`, `system upgrade` y `system dataplane restart` los ejecuta el sistema, con su propia VTY, en la misma terminal. Usted no necesita hacer nada distinto.
* Un `system upgrade` recrea el contenedor de gestión al final. Un login que llega en esos segundos **espera** hasta 20 segundos, y dice una vez que la VTY se está reiniciando por una actualización. Si se acaba el tiempo, vale la tabla de [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4): `root` y `prisma-admin` caen en un shell con el motivo impreso, y las demás cuentas ven el motivo y la sesión termina.


:::info
Para que los logins vuelvan a usar la VTY del sistema en lugar de la del contenedor, cree el archivo `/etc/prisma-routing/vty-on-host`. Es una salida para diagnóstico, no una configuración del día a día.

:::


:::info
`install.sh` **no** cambia el shell de login de nadie, a menos que `PRISMA_VTY_LOGIN=1` esté definido. En una Debian existente la máquina puede tener otras funciones, y cambiar el shell de root en silencio es el tipo de sorpresa que el operador descubre en el peor momento.

:::

# Ver también

* Vuelva a [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4)
