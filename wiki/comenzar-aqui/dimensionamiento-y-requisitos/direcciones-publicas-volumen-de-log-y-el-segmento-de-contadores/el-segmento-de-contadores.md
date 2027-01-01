# El segmento de contadores

Esta página explica el segmento de contadores del dataplane, que tumba todo el reenvío cuando se llena. Un equipo de CGNAT común no se acerca al límite. Léala si usted crea **una interfaz por cliente**.


:::info
**En pocas palabras:** el equipo dimensiona el segmento solo en el arranque, a partir de la configuración. El self-test dice cuánto está gastado. Solo cambie el tamaño a mano si su topología crea interfaces con el equipo funcionando.

:::

# Qué es y cuándo se llena

El dataplane publica todos sus contadores en un segmento de memoria de tamaño **fijo**. Cada interfaz que carga ocupa una parte de ese segmento: cerca de 2,4 kB, más 200 bytes por thread del dataplane. El segmento no crece.


:::warning
Cuando el segmento se llena, el dataplane **no rechaza la interfaz siguiente: aborta**. El equipo pierde todo el reenvío, de una vez, y no escribe ninguna explicación antes de caer.

:::

El tamaño de fábrica es el del propio dataplane: **32 MB**. Cuánto cabe en él depende del número de threads, porque cada thread suma contadores a cada interfaz. Medido con subinterfaces VLAN:

| Threads del dataplane | Abortó después de |
|----------------------:|------------------:|
| 1                     | 7\.800 interfaces |
| 3                     | 5\.100 interfaces |
| 8 (una máquina de ocho núcleos) | 3\.300 interfaces |

Con el segmento en 1 GB, un equipo llegó a 40.000 interfaces. Ahí se detuvo la medición, no donde encontró un límite.

**Un suscriptor no es una interfaz.** 200 mil suscriptores detrás de un pool comparten un puñado de puertos. Quien se acerca al límite es quien crea una interfaz por cliente: una subinterfaz QinQ por suscriptor, por ejemplo, o una sesión PPPoE, que también es una interfaz.

# Cómo lo dimensiona el equipo solo

En el arranque, el equipo cuenta:

* las interfaces que nombra el archivo de configuración;
* el lado Linux de cada par que el dataplane mantiene con Linux;
* el máximo de sesiones PPPoE que permite la configuración.

Para cada una, reserva **tres veces lo que pesan sus contadores** en los threads que va a correr el equipo: unos 7,9 kB en un thread, 12,1 kB en ocho. Tres veces porque hacer crecer la tabla de contadores exige la copia vieja y la nueva al mismo tiempo, y el aborto medido llegó a 2,5 veces el peso.

* Si esas interfaces caben en los 32 MB de fábrica, **no escribe nada**. Reservar menos de lo que el dataplane ya da gratis solo le quitaría contadores a su equipo.
* Nunca le da al segmento más de un cuarto de la memoria que mantiene el plano de control. Una configuración que pediría más recibe ese techo, y el ajuste de arranque dice cuántas interfaces admite.

Lo que ningún archivo de configuración tiene es la interfaz creada **mientras el equipo funciona** (salvo las sesiones PPPoE, cuyo máximo declara la configuración). Si su topología crea interfaces en tiempo de ejecución, el número es suyo: vea la sección de abajo.


:::warning
**El tamaño nuevo solo vale en el próximo inicio del dataplane.** El segmento se lee cuando arranca y nunca crece después. Si usted crea miles de subinterfaces en un equipo que ya está encendido, gastan el segmento con el que arrancó ese equipo. El cálculo entra en el archivo de configuración del dataplane en el arranque siguiente, y vale a partir de ahí.

:::

# Qué dice el self-test

El self-test de arranque imprime cuánto del segmento está gastado, sobre cuántas interfaces, y **quién eligió el tamaño**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

La última línea tiene tres respuestas posibles:

| Línea | Quién eligió |
|-------|--------------|
| `VPP's own default, which this product does not set` | El valor por defecto del dataplane |
| `chosen by prisma-routing-tune from this box's configuration` | Lo calculó el equipo |
| `set in /etc/prisma-routing/vpp-base.conf` | Usted        |

Pasada la mitad, se vuelve un aviso. Pasadas las tres cuartas partes, se vuelve una **falla**, con lo que pasa cuando se llena y con qué hacer al respecto. Tres cuartas partes, y no noventa por ciento, porque el último pedazo no es aprovechable: la tabla de contadores es un solo bloque de memoria, y crecer significa copiarla entera.

# Cómo elegir el tamaño usted mismo


1. Edite `/etc/prisma-routing/vpp-base.conf`, el archivo base del dataplane:

   ```
   statseg {
     size 256M
   }
   ```
2. Reinicie el equipo.

El ajuste automático de arranque **nunca sobrescribe** ese fragmento. Agrega los bloques que calcula **después** de lo que está en ese archivo. Cuando existe un `statseg` suyo, no escribe ninguno: el número pasa a ser enteramente suyo, aunque sea menor de lo que pediría su cuenta.


:::warning
**Ese segmento es RAM que sale del resto.** No pida 1 GB en un equipo de 6 GB por precaución. Pida lo que pide el número de interfaces de su topología, y verifique en el self-test del arranque siguiente cuánto de eso se está usando realmente.

:::

# Cómo saber si salió bien

En el arranque siguiente, el self-test muestra `[ ok ] statistics segment`, con el gasto por debajo de la mitad y `size: set in /etc/prisma-routing/vpp-base.conf`.

# Ver también

* Vuelva a [Direcciones públicas, volumen de log y el segmento de contadores](/s/wiki-es/doc/direcciones-publicas-volumen-de-log-y-el-segmento-de-contadores-16goPreSnQ)
