# Direcciones públicas, volumen de log y el segmento de contadores

Cuántas direcciones públicas pide su número de suscriptores, cuánto log genera eso y el segmento de contadores. Esta página forma parte de [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).

# El segmento de contadores, que tira el dataplane cuando se llena

El dataplane publica todos sus contadores en un segmento de memoria de tamaño **fijo**. Cada interfaz que carga ocupa una parte de ese segmento (cerca de 2,4 kB, más 200 bytes por hilo del dataplane), y el segmento no crece.

Cuando se llena, el dataplane **no rechaza la interfaz siguiente: aborta**. El equipo pierde todo el reenvío, de una vez, y no escribe ninguna explicación antes de caerse.

El tamaño de fábrica es el del propio dataplane: **32 MB**. Cuánto cabe en él depende del número de hilos, porque cada hilo suma contadores a cada interfaz. Medido con subinterfaces VLAN: un equipo de un hilo abortó después de **7.800**, uno de tres hilos después de **5.100**, y uno de ocho hilos (lo que recibe una máquina de ocho núcleos) después de **3.300**. Con el segmento en 1 GB, un equipo llegó a 40.000 interfaces, que fue donde se detuvo la medición y no donde encontró un límite.

**Un equipo de CGNAT común no se acerca a eso.** Un suscriptor no es una interfaz: 200 mil suscriptores detrás de un pool comparten un puñado de puertos. Quien se acerca es quien crea **una interfaz por cliente**, una subinterfaz QinQ por suscriptor, por ejemplo, o una sesión PPPoE, que también es una interfaz.


:::info
**El equipo dimensiona ese segmento por sí solo, a partir de lo que su configuración hace cargar al dataplane.** En el arranque cuenta las interfaces que nombra el archivo de configuración, el lado Linux de cada par que el dataplane mantiene con Linux y el máximo de sesiones PPPoE que permite la configuración, y reserva para cada una **tres veces lo que pesan sus contadores** en los hilos que va a ejecutar el equipo: unos 7,9 kB en un hilo, 12,1 kB en ocho. Tres veces porque hacer crecer la tabla de contadores exige la copia vieja y la nueva al mismo tiempo, y el aborto medido llegó a 2,5 veces el peso.

Si esas interfaces caben en los 32 MB de fábrica, **no escribe nada**: reservar menos de lo que el dataplane ya da gratis solo le quitaría contadores a su equipo. Y nunca le da al segmento más de un cuarto de la memoria que mantiene el plano de control: una configuración que pediría más recibe ese techo, y el ajuste de arranque dice cuántas interfaces admite.

:::

Fuera de las sesiones PPPoE, cuyo máximo declara la configuración, lo que ningún archivo de configuración tiene es la interfaz creada **mientras el equipo está en ejecución**. Si su topología crea interfaces en tiempo de ejecución, el número es suyo y está en la sección siguiente.

**El tamaño nuevo solo vale en el próximo inicio del dataplane.** El segmento se lee cuando arranca y nunca crece después: si usted crea miles de subinterfaces en un equipo que ya está encendido, gastan el segmento con el que arrancó ese equipo. El cálculo entra en el archivo de configuración del dataplane en el arranque siguiente, y vale a partir de ahí.

El self-test de arranque imprime cuánto del segmento está gastado, sobre cuántas interfaces, y **quién eligió el tamaño**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

Hay tres respuestas posibles en esa última línea: el valor predeterminado del dataplane, `chosen by prisma-routing-tune from this box's configuration` cuando fue el equipo el que lo calculó, y `set in /etc/prisma-routing/vpp-base.conf` cuando fue usted.

Pasada la mitad, esto se convierte en una advertencia. Pasados tres cuartos se convierte en una **falla**, con lo que sucede cuando se llena y qué hacer al respecto. Tres cuartos, y no noventa por ciento, porque el último tramo no es aprovechable: la tabla de contadores es un solo bloque de memoria, y crecer significa copiarla completa, lo que exige la copia vieja y la nueva al mismo tiempo.

## Cómo elegir el tamaño usted mismo

En `/etc/prisma-routing/vpp-base.conf`, que es el archivo base que usted edita:

```
statseg {
  size 256M
}
```

Reinicie el equipo después. El ajuste automático de arranque **nunca sobrescribe** ese fragmento: agrega los bloques que calcula **después** de lo que hay en ese archivo, y cuando existe un `statseg` suyo no escribe ninguno: el número pasa a ser enteramente suyo, incluso si es menor de lo que pediría su cuenta.


:::warning
**Ese segmento es RAM que sale del resto.** No pida 1 GB en un equipo de 6 GB por precaución. Pida lo que pide el número de interfaces de su topología, y verifique en el self-test del arranque siguiente cuánto de eso se está usando realmente.

:::

# Cuántas direcciones públicas

En el **modo determinístico** todo suscriptor ocupa su bloque esté en línea o no. La cuenta es directa:

```
direcciones públicas = suscriptores × block-size ÷ 64512
```

(64512 es el rango útil de puertos, de 1024 a 65535.)

| Suscriptores | Bloque | Direcciones | Prefijo |
|-------------:|-------:|------------:|---------|
| 50\.000      | 512    | \~397       | `/23`   |
| 100\.000     | 512    | \~794       | `/22`   |
| 200\.000     | 512    | \~1.588     | `/21`   |
| 200\.000     | 256    | \~794       | `/22`   |
| 200\.000     | 1024   | \~3.175     | `/20`   |

El **modo dinámico** asigna solo a quien está usando, así que admite sobresuscripción y la necesidad baja bastante, a cambio de volver a generar log.

## En modo dinámico, dimensione según el número que garantiza el equipo

En un equipo con más de un worker, los bloques de un pool dinámico se **reparten entre los workers**: cada bloque pertenece a un solo worker, y cada suscriptor sale por un solo worker. Los dos repartos se calculan de formas diferentes, así que no siempre coinciden: un suscriptor puede recibir "sin bloque libre" mientras sobran bloques en la porción de otro worker.

Por eso `show cgnat pool` muestra **dos** números en un pool dinámico:

```
capacity     768 subscribers (usable 768)
             384 whatever the addresses are: blocks are sharded 2 ways and a subscriber draws only from its own worker's slice
```

* el primero es el **techo**: lo que atiende el pool si los suscriptores se distribuyen perfectamente entre los workers;
* el segundo es el **piso garantizado**: lo que atiende el pool independientemente de qué direcciones internas estén en línea.

**Dimensione según el segundo.** El primero depende de la suerte en el plan de direccionamiento, y la suerte no es un número de compra.

La segunda línea solo aparece cuando hay algo que perder. Un pool con bloques de sobra para toda dirección interna no pierde nada con el reparto, y en ese caso el equipo imprime solo el techo.

La distancia entre los dos se reduce rápido a medida que el pool crece en relación con el número de workers. Medido, con los suscriptores distribuidos aleatoriamente por el rango interno:

| Bloques en el pool | Workers | Garantizado | Atendidos en la práctica | Pérdida |
|-------------------:|--------:|------------:|-------------------------:|--------:|
| 12                 | 2       | 6           | \~10,6                   | 11%     |
| 48                 | 4       | 12          | \~43,3                   | 10%     |
| 192                | 4       | 48          | \~183                    | 4,5%    |
| 768                | 8       | 96          | \~742                    | 3,4%    |
| 7\.936             | 8       | 992         | \~7.848                  | 1,1%    |

Y la pérdida **desaparece** cuando las direcciones internas se entregan en secuencia desde el inicio del rango, que es el caso de un pool DHCP que se llena de abajo hacia arriba. Un plan de direccionamiento contiguo no pierde nada; un plan con huecos pierde lo de la columna de la derecha.


:::warning
La conclusión práctica: en modo dinámico, **un pool pequeño con muchos workers es el peor caso**. Un pool de 12 bloques con 8 workers garantiza un único suscriptor. Si el pool es pequeño por elección (y en el modo dinámico suele serlo, ya que existe justamente para ahorrar IPv4), prefiera menos workers o un pool más grande antes que descubrirlo con el cliente en la línea.

:::


:::info
Un bloque más pequeño ahorra direcciones y aprieta al suscriptor. 512 puertos atienden el uso residencial común con holgura; por debajo de 256, las aplicaciones que abren muchas conexiones simultáneas (un navegador con muchas pestañas, un cliente de torrent) empiezan a toparse con el límite. Haga seguimiento con `show cgnat top` antes de reducir.

:::

# Volumen de log

Premisas explícitas, para orden de magnitud y no para precisión: 200 mil suscriptores, modo dinámico, un bloque renegociado \~5 veces por día por suscriptor activo, \~40 bytes por registro con el encuadre IPFIX.

| Escenario | Registros/día | Volumen bruto/día | Un año |
|-----------|--------------:|------------------:|-------:|
| BPA (asignación + liberación) | \~2 millones  | \~80 MB           | decenas de GB |
| NAT por flujo (referencia) | \~40 millones | \~1,6 GB          | decenas de TB |
| Determinístico | 0             | 0                 | 0      |

## Los registros tienen su propio sistema de archivos

El instalador crea tres particiones (ESP, raíz y `/var/log/prisma-routing`) en lugar de dejar todo junto. Lo que queda en el tercer volumen es el **trail de configuración** y el **spill** del exportador: este equipo no almacena registros de conexión, los exporta, y quien los almacena durante el año que exige el Marco Civil (Ley 12.965/2014 de Brasil; los requisitos de retención varían según el país) es el colector.


:::warning
Si comparte el sistema de archivos con el resto, un log que se llena impide que la máquina grabe su propia configuración y su propio trail, porque está ocupada registrando quién se conectó a qué. Con un volumen propio, un log lleno es solo un log lleno.

:::

El tamaño predeterminado es aritmético y la cuenta aparece en pantalla: \~80 MB por día para 200 mil suscriptores en modo dinámico, o cerca de **29 GB por año**. El modo determinístico no registra ninguna asignación y casi no necesita espacio; por eso esto es una pregunta y no una constante. La raíz nunca queda con menos de 8 GB.

En una instalación desatendida, `prisma-routing.log-gb=` responde esa pregunta en la línea de comandos del kernel.

El volumen se monta con `nofail`: una máquina que no arranca porque desapareció el volumen de registros es una máquina a la que nadie puede entrar para descubrir el porqué. Por eso el self-test de arranque **reporta dónde están los registros**; sin eso, un equipo cuyo volumen no se montó arranca calladito grabando en la raíz.

Esa tabla es el argumento comercial del CGNAT por bloque en una línea: almacenar un año de registros pasa de decenas de terabytes a decenas de gigabytes, o a nada. Es un argumento sobre el disco del **colector**, no sobre el de este equipo.

# Ver también

* [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — la página que reúne este tema
