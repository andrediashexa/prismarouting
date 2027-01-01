# Registros y PPPoE: los contenedores auxiliares

Esta página describe los dos contenedores que aíslan tareas que podrían estorbar al reenvío: el envío de los registros al colector y el PPPoE.


:::info
**En pocas palabras:** los dos tienen memoria propia limitada. Si un colector se traba o el PPPoE falla, quien sufre es su contenedor, nunca el dataplane.

:::

# Registros (log)

|     |     |
|-----|-----|
| Qué guarda | El envío de los registros de bloque al colector: syslog e IPFIX por TCP, con el archivo de desborde, su reposición y la reconexión, y normalmente también el IPFIX por UDP |
| Red | La del propio sistema: sale con la misma ruta, el mismo origen y la misma VRF que usaría el dataplane |
| Qué comparte con el sistema | El segmento de memoria donde el dataplane deja cada evento, y `/var/log/prisma-routing`, donde quedan los archivos de desborde |
| Límites | Memoria propia limitada: si un colector se traba, es este contenedor el que se queda sin memoria, nunca el dataplane |
| Cuando se detiene | El dataplane vuelve a enviar los registros él mismo en cerca de un segundo |

Un exportador UDP en una VRF, o en un origen que el contenedor no puede usar, queda siempre en el dataplane. `show cgnat logging` dice quién está enviando y por qué.

# PPPoE

|     |     |
|-----|-----|
| Qué guarda | La terminación de los suscriptores PPPoE y el cliente RADIUS, al mando del PPPoE del dataplane |
| Cuándo arranca | Solo en un equipo con PPPoE configurado. El `commit` que genera su configuración lo inicia o lo reinicia, y un equipo sin PPPoE nunca lo corre |
| Red | La del propio sistema, por donde se alcanza el RADIUS |
| Qué comparte con el sistema | El socket de la API del dataplane, la configuración que generó la VTY (solo lectura) y `/var/log/prisma-routing` |
| Límites | Memoria y procesos propios, y es el primero que el sistema termina si falta memoria: una falla del PPPoE no se lleva el reenvío, el enrutamiento ni la VTY |
| Cuando se detiene | Cierra cada sesión con el suscriptor y con el RADIUS antes de salir |

# Próximo paso

* [El backplane: la red interna 128.0.0.0/8](/s/wiki-es/doc/el-backplane-la-red-interna-1280008-KQBMWYNPJv)
