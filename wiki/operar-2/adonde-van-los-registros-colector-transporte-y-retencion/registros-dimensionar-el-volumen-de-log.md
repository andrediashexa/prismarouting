# Registros: dimensionar el volumen de log

Esta página ayuda a elegir el tamaño del volumen de log. **El tamaño del volumen es cuánto tiempo aguanta el equipo un colector inalcanzable.**


:::info
**En pocas palabras:** con los 30 GB por defecto, con un transporte activo y 200 mil suscriptores en BPA, el equipo aguanta cerca de 267 días de colector caído en IPFIX sobre TCP, o 53 días en syslog. Nada en el volumen es el historial de conexiones: solo cubre caídas del colector.

:::

# Dónde se elige

El instalador pregunta cuántos gigabytes dar al volumen del trail y del desborde. El valor por defecto es 30 GB. En una instalación sin preguntas, la respuesta va en `prisma-routing.log-gb=<n>` o `log-gb` en el archivo de respuestas.

# Cómo se calcula el tope

El desborde de cada transporte se detiene en un tope sacado del volumen:


1. Parte del tamaño que informa el sistema de archivos.
2. Resta el mayor entre 1 GB y un décimo. Eso queda reservado para el trail de configuración y, en un equipo que es el BNG, el historial de sesiones PPPoE.
3. Divide entre los transportes TCP activos (IPFIX sobre TCP y syslog: la mitad para cada uno con los dos activos).
4. Nunca queda en menos de 256 MB.

Lo que pasa del tope se descarta y se cuenta.

En los 30 GB por defecto, el sistema de archivos informa 30.065 MB, y un transporte se queda con 27.059 MB.


:::warning
**Sin volumen propio, el tope baja a 256 MB.** Si el desborde no está en un volumen propio (el volumen no se montó en el arranque, por ejemplo), un desborde mayor llenaría el disco del propio sistema e impediría que el equipo grabe la configuración. El `show cgnat logging` dice cuál de los dos es, debajo de la línea `file` de cada transporte, y cuántos días aguanta el tope.

:::

# Cuánto tiempo aguanta el tope

La cuenta parte de cerca de 2 millones de registros por día para 200 mil suscriptores en modo BPA. El desborde guarda lo que va por el cable: el IPFIX sobre TCP envía cada registro en un mensaje propio, de cerca de 53 bytes, y una línea syslog ocupa cerca de 267.

En los 30 GB por defecto, con un transporte activo (27.059 MB):

| Suscriptores en modo BPA | IPFIX sobre TCP por día | Lo que aguantan 27.059 MB | syslog por día | Lo que aguantan 27.059 MB |
|--------------------------|------------------------:|---------------------------|---------------:|---------------------------|
| 50 mil                   | 27 MB                   | cerca de 3 años           | 134 MB         | cerca de 7 meses          |
| 200 mil                  | 106 MB                  | cerca de 267 días         | 534 MB         | cerca de 53 días          |
| 1 millón                 | 530 MB                  | cerca de 53 días          | 2,7 GB         | cerca de 10 días          |

* Con los dos transportes activos, cada uno aguanta la mitad de eso.
* En el tope fijo de 256 MB, 200 mil suscriptores aguantan cerca de 2 días en IPFIX y medio día en syslog.

Es una estimación de orden de magnitud, con un bloque renegociado unas cinco veces por día por suscriptor activo. Su rotación de bloques, y el tamaño de las identidades de los suscriptores en syslog, cambian el número. En modo determinístico sin `reserve` casi nada se exporta, y el volumen sirve prácticamente solo al trail.


:::warning
**Un colector caído por más tiempo del que aguanta el tope es pérdida de registros**, y un volumen lleno también. El desborde pasa a descartarse (contado, pero descartado), y esos registros nunca llegan al colector. Monitoree el colector, no solo el equipo: el desborde existe para cubrir una caída corta, no para reemplazar al colector.

:::

# Espejo en dos discos

Si el equipo tiene un segundo disco, el instalador ofrece espejar este volumen en él. Lo que hay ahí son registros que el colector todavía no recibió. Un disco que se los lleve abre un hueco en el año de retención que nada en el equipo recompone.

# Próximo paso

[Registros: verificar la exportación](/s/wiki-es/doc/registros-verificar-la-exportacion-GuYVIMkdZK)
