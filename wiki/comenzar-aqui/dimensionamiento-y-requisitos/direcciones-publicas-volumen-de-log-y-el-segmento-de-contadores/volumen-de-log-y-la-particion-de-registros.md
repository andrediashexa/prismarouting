# Volumen de log y la partición de registros

Esta página muestra cuánto log genera cada modo del CGNAT, y por qué el equipo guarda los registros en su propio sistema de archivos.

# Cuánto log

Las premisas, como orden de magnitud y no como precisión: 200 mil suscriptores, modo dinámico, un bloque renegociado \~5 veces por día por suscriptor activo, \~40 bytes por registro con el encuadre IPFIX (el formato estándar de log de flujos).

| Escenario | Registros/día | Volumen bruto/día | Un año |
|-----------|--------------:|------------------:|-------:|
| BPA (asignación + liberación) | \~2 millones  | \~80 MB           | decenas de GB |
| NAT por flujo (referencia) | \~40 millones | \~1,6 GB          | decenas de TB |
| Determinístico | 0             | 0                 | 0      |

Esta tabla es el argumento comercial del CGNAT por bloque en una línea: guardar un año de registros pasa de decenas de terabytes a decenas de gigabytes, o a nada. Eso pesa en el disco del **colector** (el servidor que recibe y guarda los logs), no en el de este equipo.

# Los registros tienen su propio sistema de archivos

El instalador crea tres particiones: ESP, raíz y `/var/log/prisma-routing`. El tercer volumen guarda la **traza de configuración** y el **spill** del exportador (lo que queda guardado cuando el colector no recibe).

Este equipo no guarda registros de conexión: los exporta. Quien los guarda durante el año que exige el Marco Civil es el colector.


:::warning
Si el log compartiera el sistema de archivos con el resto, un log lleno le impediría a la máquina grabar su propia configuración y su propia traza, porque estaría ocupada registrando quién se conectó a qué. Con un volumen propio, un log lleno es solo un log lleno.

:::

## El tamaño del volumen

* El tamaño por defecto es aritmético, y la cuenta aparece en pantalla: \~80 MB por día para 200 mil suscriptores en modo dinámico, o cerca de **29 GB por año**.
* El modo determinístico no registra ninguna asignación y casi no necesita espacio. Por eso el tamaño es una pregunta del instalador, y no una constante.
* La raíz nunca queda con menos de 8 GB.
* En una instalación desatendida, `prisma-routing.log-gb=` responde esa pregunta en la línea de comandos del kernel.

## Si el volumen no se monta

El volumen se monta con `nofail`. Una máquina que no arranca porque desapareció el volumen de registros es una máquina en la que nadie puede entrar para descubrir por qué.

Por eso el self-test de arranque **reporta dónde están los registros**. Sin eso, un equipo cuyo volumen no se montó arrancaría callado grabando en la raíz.

# Próximo paso

[El segmento de contadores](/s/wiki-es/doc/el-segmento-de-contadores-4zeTIFioX9)
