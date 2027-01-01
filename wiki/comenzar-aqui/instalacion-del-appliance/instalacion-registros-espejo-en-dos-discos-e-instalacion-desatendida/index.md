# Instalación: registros, espejo en dos discos e instalación desatendida

Esta página trata tres decisiones de la instalación: el volumen donde quedan los registros, el espejo de ese volumen en dos discos y la instalación sin preguntas. Forma parte de [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM).


:::info
**En pocas palabras:** el equipo no guarda registros de conexión, los exporta. El volumen de log guarda el trail de configuración y lo que el colector todavía no recibió. Con un segundo disco, usted puede hacer un espejo de ese volumen. Para instalar sin preguntas, use un archivo de respuestas.

:::

# Guía

| Página | Qué responde |
|--------|--------------|
| [El volumen de log](/s/wiki-es/doc/el-volumen-de-log-qJoUmUVZvt) | Las tres particiones, qué queda en el volumen de log y cómo elegir el tamaño |
| [Espejo del volumen de log en dos discos](/s/wiki-es/doc/espejo-del-volumen-de-log-en-dos-discos-7ASsTNYyCT) | Por qué hacer espejo solo de ese volumen, y cómo el self-test muestra el estado del espejo |
| [Instalación desatendida](/s/wiki-es/doc/instalacion-desatendida-puZm7fvCJf) | Los parámetros de la línea de comandos del kernel y el archivo de respuestas |

# Ver también

* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM): la página que reúne este tema
* [Volumen de log y la partición de registros](/s/wiki-es/doc/volumen-de-log-y-la-particion-de-registros-s3saOFtvya): cuánto log genera cada modo del CGNAT
