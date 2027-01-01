# Lo que pregunta el instalador

Esta página enumera todo lo que pregunta el instalador y cuándo se rechaza cada respuesta. Todo se pregunta antes de cualquier escritura.


:::info
No se escribe ningún byte en el disco antes de que todas las respuestas estén reunidas y sean válidas.

:::

| Pregunta | Se rechaza cuando |
|----------|-------------------|
| Disco de destino | No es un dispositivo de bloques, o es el medio desde el que arrancó el sistema |
| Hostname | Contiene caracteres que un hostname no puede tener |
| Zona horaria | No existe esa zona en `/usr/share/zoneinfo` |
| Gigabytes del volumen de log | No es un número entero, es menor que 1 GB, o dejaría el sistema con menos de 8 GB |
| Disco del espejo | Es el disco de destino, el medio de arranque, una partición, o es demasiado pequeño para el volumen de log |
| Placa de gestión | Esta máquina no tiene una placa con ese nombre |
| Dirección de gestión | No es `dhcp`, no es `none` y no es una dirección con prefijo entre 1 y 32 |
| Gateway  | No es una dirección, no está en la subred de la dirección, o vino junto con `dhcp` |
| Contraseña de root | Está vacía, o las dos entradas no coinciden |

El volumen de log y el espejo se explican en [Instalación: registros, espejo en dos discos e instalación desatendida](/s/wiki-es/doc/instalacion-registros-espejo-en-dos-discos-e-instalacion-desatendida-KSpTqspkA2). La red de gestión, en [Instalación: la red de gestión](/s/wiki-es/doc/instalacion-la-red-de-gestion-1ZyoZ15vyW).

# Próximo paso

[Verificar el primer arranque](/s/wiki-es/doc/verificar-el-primer-arranque-Arfvj2zu4p)
