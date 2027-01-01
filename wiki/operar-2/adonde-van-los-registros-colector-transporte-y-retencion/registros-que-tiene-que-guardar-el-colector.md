# Registros: qué tiene que guardar el colector

Guardar las líneas no basta. Para que un registro responda a una orden judicial dentro de once meses, el colector tiene que guardar también lo que les da sentido. Esta página lista qué.

# La lista

| Qué | Por qué |
|-----|---------|
| **El template IPFIX** de cada exportador | sin él, los registros son bytes |
| **El marcador de reinicio**, `systemInitTimeMilliseconds` (IE 160) | es lo que distingue un equipo que se cayó de uno que sigue reteniendo el bloque |
| **El número de empresa** de cada exportador syslog | es por él que el colector reconoce de quién es el formato |
| **La identidad del suscriptor** | vincula el bloque con una persona |
| **El instante de cada registro, en UTC** | permite poner IPFIX y syslog lado a lado |

# El template IPFIX

El **template** es el "molde" que dice cómo leer los bytes de cada registro IPFIX. El equipo envía el template al comienzo de cada conexión TCP y lo repite cada minuto. El registro de bloque sobre TCP usa el template **258**. Un colector con el 256 de una versión antigua en caché simplemente espera el nuevo.

# El marcador de reinicio

Guarde el último valor por exportador y dominio de observación.

* Mientras el valor no cambia, una asignación sin liberación sigue vigente.
* Cuando cambia, toda asignación abierta de antes terminó en ese reinicio.

En syslog, llega como la línea `BOOT-MARKER`. En UDP, el equipo lo reenvía cada 30 segundos. En TCP y en syslog, va una vez por arranque, al comienzo del flujo, y una vez más justo después de entregar un desborde cuyo tope descartó registros.

# El número de empresa

Cada línea syslog lleva el dato estructurado como `cgnat@<número>`. El número es suyo, no tiene valor por defecto, y el equipo rechaza `logging syslog` sin él.

# La identidad del suscriptor

Va en `subscriberId` en syslog y en el elemento 371 `userName` en IPFIX sobre TCP. Viene siempre, con el nombre de la tabla de identidad o `unknown`. El UDP no la lleva.


:::warning
**La identidad es un dato personal.** Es la razón por la que el log necesita protección.

:::

# El instante

Es el instante del evento, en UTC, con precisión de milisegundo, igual en los dos formatos.

# Guarde la asignación y la liberación

La liberación repite la identidad que dijo la asignación, así que cualquiera de los dos registros de un bloque responde por sí solo. Aun así, guarde los dos: la liberación es lo que cierra el intervalo. Sin ella, la pregunta *"¿quién tenía este puerto a las 14 h?"* tiene dos respuestas.

# Próximo paso

[Registros: cuando el colector desaparece](/s/wiki-es/doc/registros-cuando-el-colector-desaparece-qYyHjLm84p)
