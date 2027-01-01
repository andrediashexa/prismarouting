# Direcciones públicas, volumen de log y el segmento de contadores

Esta página reúne tres cuentas de dimensionamiento: cuántas direcciones públicas pide su número de suscriptores, cuánto log genera eso, y el segmento de contadores, que tumba el dataplane cuando se llena. Forma parte de [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).


:::info
**En pocas palabras:**

* **Direcciones públicas:** en el determinístico, `suscriptores × block-size ÷ 64512`. En el dinámico, dimensione por el piso garantizado que muestra `show cgnat pool`.
* **Log:** en el dinámico, \~80 MB por día para 200 mil suscriptores. En el determinístico, cero.
* **Segmento de contadores:** el equipo lo dimensiona solo. Solo importa si usted crea una interfaz por cliente.

:::

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [Cuántas direcciones públicas](/s/wiki-es/doc/cuantas-direcciones-publicas-EQS7ItjfFn) | La cuenta del determinístico, y por qué el dinámico tiene un techo y un piso garantizado |
| [Volumen de log y la partición de registros](/s/wiki-es/doc/volumen-de-log-y-la-particion-de-registros-s3saOFtvya) | Cuánto log genera cada modo, y por qué los registros tienen su propio sistema de archivos |
| [El segmento de contadores](/s/wiki-es/doc/el-segmento-de-contadores-4zeTIFioX9) | Qué es, cuándo se llena y cómo elegir el tamaño |

# Ver también

* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): la página que reúne este tema
* [¿Cuánta máquina y cuántas IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg): la cuenta rápida
