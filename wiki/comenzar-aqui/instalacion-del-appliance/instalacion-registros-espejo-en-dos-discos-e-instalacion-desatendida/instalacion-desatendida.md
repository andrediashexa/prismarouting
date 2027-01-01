# Instalación desatendida

Esta página muestra cómo instalar sin responder preguntas en la consola, para laboratorio, pruebas de arranque y PXE. Las respuestas vienen de la línea de comandos del kernel o de un archivo.


:::info
**En pocas palabras:** prefiera el archivo de respuestas. Saca la contraseña de la línea de comandos del kernel, donde cualquier proceso del medio puede leerla.

:::

# Los parámetros de la línea de comandos del kernel

| Parámetro | Efecto |
|-----------|--------|
| `prisma-routing.install` | Pregunta todo en la consola |
| `prisma-routing.install=/dev/vda` | Usa ese disco, y sigue preguntando el resto |
| `prisma-routing.hostname=<nome>` | Responde la pregunta del hostname |
| `prisma-routing.timezone=<zona>` | Responde la pregunta de la zona horaria |
| `prisma-routing.password=<senha>` | Responde la pregunta de la contraseña de root |
| `prisma-routing.log-gb=<n>` | Gigabytes para los registros de conexión |
| `prisma-routing.mirror=<disco>` | Hace espejo de los registros en ese segundo disco |
| `prisma-routing.mgmt-interface=<placa>` | Placa por la que se gestiona el equipo |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, o `none` |
| `prisma-routing.mgmt-gateway=<ip>` | Solo con dirección estática |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | Solo con dirección estática |
| `prisma-routing.answers[=<arquivo>]` | Lee las respuestas de un archivo (sección siguiente) |
| `prisma-routing.yes` | Omite las confirmaciones y después **apaga la máquina** |


:::warning
**Cuidado con** `**prisma-routing.password**`**:** la línea de comandos del kernel queda legible para todos en `/proc/cmdline` durante toda la vida del sistema que arrancó. No sobrevive en la máquina instalada, pero cualquiera conectado al medio durante la instalación puede leerla. Para una instalación presencial, déjela fuera y responda en el prompt. Para una instalación desatendida, use el archivo de respuestas.

:::

## Lo que `prisma-routing.yes` hace por sí solo

* **Red de gestión:** queda en `none`, y el instalador lo dice. Una instalación desatendida que quiere red de gestión pasa `prisma-routing.mgmt-address=`, y entonces el instalador usa la placa por la que el medio está alcanzando la red. O pase `prisma-routing.mgmt-interface=` para elegir otra.
* **Volumen de log:** sin `prisma-routing.log-gb`, el instalador toma el valor predeterminado **y dice que lo tomó**. Una instalación desatendida no tiene consola desde donde responder, y una pregunta que nadie puede responder es una instalación colgada.
* **Apagado al final:** no es por comodidad. Sin él la máquina se queda en un prompt de login hasta que alguien la apague, y el mensaje de finalización sale truncado.

# Respuestas en un archivo

Es el camino recomendado: las mismas respuestas, con la contraseña entre ellas, leídas de un archivo en lugar de publicadas para todo proceso del medio.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <a senha de root desta caixa>
yes      = yes
```

* `prisma-routing.answers` sin valor lee `prisma-routing.answers` en la raíz del medio. Con valor, lee la ruta indicada.
* Las claves son `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` y `yes`, con el mismo significado que los parámetros de arriba.

| Regla | Por qué |
|-------|---------|
| Una clave desconocida se **rechaza**, no se ignora | Un `password` mal escrito sería una instalación detenida en una pregunta sin consola para responder |
| Un archivo que no existe se rechaza | Caer en las preguntas es el mismo bloqueo por otro camino |
| Una respuesta dada en la línea de comandos **gana** sobre el archivo | La línea se escribe para este arranque; el archivo viaja con el medio a toda instalación |
| `#` solo empieza un comentario al **inicio** de la línea | Una contraseña puede contener `#`, y cortarla ahí instalaría un equipo con un pedazo de la contraseña |
| La contraseña nunca se imprime, ni en un error | Una línea que no se entendió se cita por su número, no por su contenido |


:::warning
**El archivo es una credencial.** Saca la contraseña de `/proc/cmdline` y la pone en el medio: quien lee el medio lee la contraseña, y la instalación lo dice en la consola. Ninguna ISO publicada trae archivo de respuestas. Escriba el suyo en el medio que usa y guarde ese medio como guardaría la contraseña. El archivo no se copia al equipo instalado.

:::

# Cómo saber si salió bien

La máquina se instala sin detenerse en ninguna pregunta y se apaga sola al final. En el arranque siguiente, sin el medio, verifique lo que dice [Verificar el primer arranque](/s/wiki-es/doc/verificar-el-primer-arranque-Arfvj2zu4p).

# Ver también

* Vuelva a [Instalación: registros, espejo en dos discos e instalación desatendida](/s/wiki-es/doc/instalacion-registros-espejo-en-dos-discos-e-instalacion-desatendida-KSpTqspkA2)
