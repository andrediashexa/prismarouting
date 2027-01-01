# El agente SNMP: versiones, acceso y seguridad

Esta página explica cómo se comporta el agente SNMP: qué versiones acepta, quién puede ver y cambiar su configuración, por qué nunca acepta escritura y qué responde cuando el dataplane se detiene.


:::info
**En pocas palabras:** solo SNMPv2c y SNMPv3 (desde la 0.144.1). Solo lectura, en dos capas. Las contraseñas nunca aparecen en el `show running-config`. Con el dataplane detenido, el agente no responde nada, a propósito.

:::

# Cómo verifica el equipo el agente

El agente se verifica por el **efecto**: se escribe el archivo, el servicio se reinicia, y si no arranca con la configuración nueva el equipo restaura la anterior y lo dice en el `commit`.

En el **arranque** es diferente. El agente que no arranca (un `listen-address` que solo existe después de que suben las interfaces, por ejemplo) se convierte en una advertencia, el resto de la configuración se aplica y el SNMP se intenta de nuevo con las interfaces arriba. Un equipo no deja de arrancar por culpa del SNMP.

# Solo v2c y v3

A partir de la versión 0.144.1, el equipo responde **solo en SNMPv2c y SNMPv3**. Una consulta en SNMPv1, incluso con la comunidad correcta, queda sin respuesta. El v1 no lleva contadores de 64 bits, así que los puertos del dataplane y los contadores de la MIB de Prisma ni siquiera aparecerían para él.

# Quién lee la configuración del SNMP

La configuración del SNMP lleva las comunidades, así que solo **root** la lee.

A partir de la versión 0.147.4, una sesión que no puede leerla (un administrador que no es root, por ejemplo) avisa debajo del `show running-config` que las líneas `snmp` son las de la última configuración guardada, y no las del equipo. Esa sesión no modifica el SNMP y solo graba un `save` con el SNMP de la configuración guardada, nunca desactivado.


:::warning
Antes de la 0.147.4, un `save` hecho en la VTY desactivaba el SNMP en el arranque siguiente y borraba la comunidad.

:::

La comunidad y las frases secretas del v3 son contraseñas que viajan por la red, y se tratan como tales: `show running-config` muestra `<set, not shown>` en su lugar.

# Solo lectura, dos veces


1. El archivo de configuración del agente que genera el equipo contiene solo `rocommunity` y `rouser`, y **nunca** `rwcommunity`.
2. Además, el propio agente responde a todo SET con `not-writable`.

La configuración pertenece a la VTY, donde se valida, se aplica con commit y se puede revertir. Un SET SNMP que reconfigura un CGNAT es una interrupción a un error de tipeo de distancia.

# Sin números viejos

Si el dataplane no está respondiendo, el agente no sirve **nada**, en lugar de los últimos valores que vio.


:::info
Un sistema de monitoreo que sigue reportando los números de ayer durante una falla **oculta** la falla; uno que reporta un hueco la muestra. Por eso la verificación de vida se ejecuta en **cada** consulta, antes de consultar la caché. Los números en sí quedan en caché diez segundos: consultar más rápido que eso devuelve el mismo valor.

:::

# Próximo paso

[Avisos: el equipo informa cuando algo cambia](/s/wiki-es/doc/avisos-el-equipo-informa-cuando-algo-cambia-gsUB1iDnQ4)
