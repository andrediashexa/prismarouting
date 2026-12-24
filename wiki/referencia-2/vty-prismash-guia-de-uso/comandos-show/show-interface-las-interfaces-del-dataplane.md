# show interface: las interfaces del dataplane

Todo lo que `show interface` muestra de cada puerto del dataplane, y cómo leerlo. Esta página forma parte de [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX).

## `show interface` — las del dataplane

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      tap0 enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

Responde por el **dataplane**, con estado, MTU, direcciones y el par del `linux_cp`. Esto último porque es el nombre que usan el FRR y el `ip`, y quien transita entre las dos herramientas necesita los dos lado a lado.

**La placa aparece con el nombre que le daba Linux.** El equipo reclama las placas solo y bautiza cada una, en el dataplane, con el nombre que tenía en Linux: la `enp1s0` sigue siendo `enp1s0`, y así aparece aquí, en el prompt y en el enrutamiento. Una placa con bloque `interface` entra en Linux con ese mismo nombre, y es el que muestra la columna **Linux**, al lado del `tap` interno que usa el par - `linux-name` solo hace falta para elegir otro. Un puerto cuyo nombre tiene barras es una placa que nadie nombró; el enrutamiento rechaza nombres de más de 16 caracteres, y el `commit` lo dice antes de intentarlo.


:::warning
Este comando ya se pasó al `vtysh`, que ve solo lo que el `linux_cp` espejó. En un equipo con una `GigabitEthernet0/12/0` configurada, la respuesta era `lo` — la lista sin las interfaces que llevan el tráfico.

Es la misma trampa del `show ip route`: la pregunta respondida por el lado equivocado.

:::

**La lista es de lo que usted configuró**: placas, subinterfaces de VLAN y loopbacks. El `local0` no aparece — es la interfaz nula del VPP y no configura nada — y el `tap` del par `linux_cp` tampoco: lo crea y lo destruye este producto, y su nombre ya está en la columna **Linux** de la interfaz a la que pertenece.

Los dos aparecían hasta la 0.103.0, con el argumento de que ocultar lo que informa el dataplane sería el comando decidiendo lo que usted puede ver. El argumento vale para interfaces que tiene el equipo; no vale para un artefacto del VPP ni para la mitad de un par — y el precio de mantenerlos era un conteo equivocado del número de placas, cada una contada dos veces, una como ella misma y otra como su `tap`. La mitad del argumento que se refería al diagnóstico sigue en pie: un `tap` **nombrado explícitamente** todavía responde, así que `show interface tap4096` muestra lo que existe en un equipo con el par roto.

**El número al final de la lista** es el de interfaces que reenvían, que es el número que hay que comparar con las placas que usted instaló.

La vista del FRR sigue en `show ip interface`.

### `show interface terse` — administrativo y enlace, separados

Una línea por interfaz, con **dos** columnas de estado:

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| `Admin` | `Link` | Qué es |
|-------|------|--------|
| `up`  | `up` | normal |
| `up`  | `down` | **es el cable, el transceiver o el otro lado** — la configuración está en pie |
| `down` | `down` | alguien escribió `shutdown` |

Son dos columnas porque son dos hechos, y la diferencia entre ellos es el defecto. Una sola columna de "estado" no distingue *alguien aplicó* `shutdown` de *se cortó la fibra* — y esa es justamente la lista que se abre cuando algo está mal. Por eso el equipo también nombra, al final, las interfaces configuradas up cuyo enlace está down: es la conclusión de la tabla, dicha sin necesidad de buscarla.

Una subinterfaz no es hardware y el dataplane no informa enlace para ella. Su enlace es el **del padre**, y es eso lo que muestra la columna — los puertos de suscriptor de un proveedor son todos subinterfaces, y una columna vacía justamente en ellos no serviría para nada.

Una dirección por línea: una interfaz con IPv4 e IPv6 aparece en dos líneas, con `inet` e `inet6` en la columna `Proto` y el nombre escrito una sola vez.

### `show interface description` — para qué sirve cada puerto

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

La descripción se guarda como la **etiqueta de la interfaz en el propio dataplane**, con espacios y todo: sobrevive a un reinicio de la VTY y dice lo mismo a quien consulte el dataplane por otro camino. Se escribe con `description <texto>` dentro de `interface <nombre>`.

La columna viene al lado de `Admin` y `Link` a propósito: la pregunta *"¿qué es este puerto?"* casi nunca viene sola — viene junto con *"¿y está funcionando?"*.

### `show interface utilization` — cuánto está pasando ahora

```
show interface utilization [<nombre>] [interval <segundos>] [count <n>]
```

`show interface` muestra un **contador**, que es un total desde el arranque. Nadie quiere el total: quiere saber si el enlace está lleno **ahora**. Para eso hacen falta dos lecturas y la división por el tiempo entre ellas — así que este comando **tarda**, y dice cuánto va a tardar antes de empezar:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  enp1s0                       8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  enp2s0                     675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    enp1s0                     0.8% of 1.00 Gbit/s
    enp2s0                    12.4% of 10.00 Gbit/s
```

| Argumento | Efecto |
|-----------|--------|
| `<nombre>` | solo las interfaces cuyo nombre empieza así |
| `interval <segundos>` | tiempo entre muestras; por defecto 2, entre 0,1 y 60 |
| `count <n>` | cuántas muestras; por defecto 5, entre 1 y 120 |

Lo que conviene saber para leer el gráfico:

* **La tasa es en bit/s**, en el múltiplo en que un operador diría el número.
* **El tiempo transcurrido se mide, no se supone.** En un equipo cargado — el único en que la pregunta interesa — dos segundos de espera no son dos segundos, y una tasa calculada por el intervalo nominal estaría equivocada justamente ahí.
* **Cuando el dataplane informa la velocidad del enlace**, la barra es la porción de esa interfaz de su propia tasa de línea, y el porcentaje es real.
* **Cuando no la informa** — una interfaz virtual, por ejemplo — la barra se escala a la mayor muestra de esa ejecución, y el equipo **lo dice** en lugar de presentar un porcentaje de una capacidad que no conoce.
* El tráfico que redondearía a nada se dibuja en el nivel más bajo, no en el trazo de base: *un hilo de tráfico* y *silencio* son respuestas diferentes.
* `Ctrl-C` termina antes del final y el gráfico sale con lo que ya se muestreó. Interrumpido antes de la segunda lectura, no hay ninguna tasa que mostrar, y el equipo lo dice en lugar de imprimir ceros.
* Los paquetes descartados durante el muestreo, y un contador que retrocedió porque alguien limpió las interfaces en el medio, se informan al final.

### `monitor interface` — lo mismo, en vivo

```
monitor interface [<nombre>...] [interval <segundos>]
```

`show interface utilization` responde durante algunos segundos y termina. `monitor interface` es la pantalla que **se queda**: redibujada en el lugar en cada muestra hasta `q` o `Ctrl-C`, con un gráfico por interfaz para cada sentido. Esta es la pantalla de un puerto que recibe un flujo de 800 kbit/s:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

| Tecla | Efecto |
|-------|--------|
| `q` o `Ctrl-C` | sale, y devuelve el terminal exactamente como estaba |
| `l`   | cambia la escala de todos los gráficos entre la propia y la tasa de línea |
| `n`, espacio, flecha a la derecha o hacia abajo, Page Down | página siguiente |
| `p`, `b`, flecha a la izquierda o hacia arriba, Page Up | página anterior |

| Argumento | Efecto |
|-----------|--------|
| `<nombre>` | esa interfaz; una palabra que no es el nombre de ninguna vale para todas las que empiezan así. Sin nombre, todas menos `local0` |
| `interval <segundos>` | tiempo entre muestras; por defecto 1, entre 0,5 y 60 |

Lo que conviene saber para leer la pantalla:

* **La escala siempre está escrita.** Por defecto cada interfaz usa la suya, redondeada a 1, 2 o 5 veces una potencia de diez — así un hilo de 10 Mbit/s en un puerto de 10G aparece. Con `l` el gráfico pasa a ser la porción de la tasa de línea, y el título dice, por ejemplo, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. Una interfaz cuya velocidad no informa el dataplane dice `no line rate known` y se queda en su propia escala.
* **Al lado de cada gráfico**: la tasa más reciente en bit/s y en paquetes por segundo, y los errores y descartes sumados sobre las muestras de la pantalla. Antes de la segunda lectura no hay tasa, y la columna dice `--` — nunca 0.
* **La ventana avanza**: tantas muestras como ancho tiene el terminal, la más nueva a la derecha. Las interfaces que no caben en la altura van a las páginas siguientes, nunca se cortan. Cabe en una consola serial de 80 columnas, y en una consola que responde en ASCII el gráfico se dibuja en ASCII.
* **El mismo muestreo de** `**show interface utilization**`, así que los dos no discrepan sobre una tasa. Si el dataplane deja de responder la pantalla no se cierra: el gráfico mantiene la última muestra y la línea de abajo dice desde cuándo.
* **No es para scripts.** En `prismash -c`, en un pipe o en un archivo el comando se rechaza e indica `show interface utilization`, sin escribir ninguna secuencia de control.
* **El costo se midió antes de fijar el valor por defecto de 1 segundo**: con 201 interfaces y tráfico, cada lectura tardó 4 ms y ocupó 2,2 ms del hilo principal del VPP — menos del 1% de un núcleo a una lectura por segundo.

### `show interface transceiver` — el módulo óptico de cada puerto

```
show interface transceiver
show interface <nombre> transceiver
```

El módulo que está en la jaula del puerto (SFP, SFP+, QSFP): quién lo fabricó, cuál es, y — cuando tiene diagnóstico (DDM) — la temperatura, la tensión, la corriente del láser y las potencias de TX y RX, cada una al lado de los límites de alarma y de advertencia **que graba el propio módulo** y diciendo si superó alguno. Es la misma lectura que da el `display transceiver ... verbose` del switch del otro lado, y es la que se compara con ella:

```
prisma> show interface enp1s0 transceiver
  enp1s0: SFP/SFP+/SFP28, LC connector, 1310 nm
    vendor      Rei do SFP (OUI 00:90:65)
    part        RSMPP8510GL-03D  revision 2.1
    serial      FP23H150378  date 2023-08-15
    read from   the dataplane, through DPDK (0000:01:00.0)
    ddm         internally calibrated; rx power is an average

                     value  hi alarm   hi warn   lo warn  lo alarm  state
    temp (C)         36.50     75.00     70.00      0.00     -5.00  ok
    voltage (V)      3.300     3.600     3.500     3.100     3.000  ok
    bias (mA)        7.500    15.000    12.000     2.000     1.000  ok
    tx power (mW)   0.6166    1.5849    1.2589    0.1514    0.1202  ok
    tx power (dBm)   -2.10      2.00      1.00     -8.20     -9.20  ok
    rx power (mW)   0.0126    1.0000    0.7943    0.0158    0.0100  low warn
    rx power (dBm)  -19.00      0.00     -1.00    -18.01    -20.00  low warn
```

* **La potencia viene en mW y en dBm**, con los límites en las dos unidades. Un receptor que lee 0 mW no tiene dBm: la línea dice `-inf` y el estado `no light` — sin luz llegando, no un nivel bajo.
* **El estado** es dónde está el valor respecto de los límites del módulo: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Estar **exactamente** en el límite no es superarlo, como marca el propio módulo. Un módulo que no graba límites (todos cero) muestra `-` en las columnas y ningún estado — no "todo en alarma".
* **Un QSFP** muestra los cuatro carriles: `bias1` a `bias4`, `tx1` a `tx4`, `rx1` a `rx4`.
* **Sin DDM, cable de cobre, jaula vacía**: cada uno dice lo que es, en una línea, en lugar de una tabla de ceros.
* **La calibración externa** (SFF-8472) se aplica: el módulo graba el conteo bruto del conversor y las constantes, y la pantalla muestra el valor ya calibrado.
* `read from` dice **de dónde** vinieron los bytes. En una placa del dataplane, por el propio DPDK, sin sacar la placa del dataplane y sin detener el reenvío; en una placa del Linux — la de gestión, una placa *hot* en AF_XDP, un puerto af_packet —, por el host, como lee el `ethtool -m`.

**El costo de la lectura.** El módulo se lee por I2C, y en el 82599 (X520) cada byte es una transacción de una fracción de milisegundo. El equipo lee la identidad y los límites una vez por minuto y, el resto de las veces, solo los 24 bytes de las lecturas; dos pedidos en menos de 2 segundos (la pantalla y el SNMP, por ejemplo) cuestan una sola lectura. La lectura se ejecuta en el hilo principal **sin detener los workers**: en un equipo con workers el reenvío no lo siente. En un equipo sin workers, el hilo principal es el que reenvía, y cada lectura lo ocupa durante algunos milisegundos.

**Cuando la lectura no ocurre.** `the card's driver cannot read a module` es un driver sin acceso al módulo (virtio, por ejemplo). `no module answered` es una jaula vacía — o un módulo que no responde. Un dataplane que no es el build para el que se hizo el equipo dice `unavailable` y no lo intenta.

**En el** `**show interface**`, aparecen dos notas debajo de la lista cuando corresponden — notas, no errores: el puerto reenvía, y la nota dice dónde mirar.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

La primera, cuando la potencia de RX de un módulo superó una de sus advertencias. La segunda, cuando los errores de CRC de un puerto superan el **0,01%** de las tramas recibidas desde que empezaron los contadores (y son al menos diez, para que un enlace que tuvo media docena al levantar no lo diga para siempre). Una óptica y una fibra limpias no cuentan ningún error — la tasa de error especificada de un enlace de 10G es de 1 bit en 10¹², algunas tramas por día —, así que una tasa de ese tamaño es fibra, conector o módulo. El puerto que motivó esto contaba 0,58%: 58 veces por encima.

# Ver también

* [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
