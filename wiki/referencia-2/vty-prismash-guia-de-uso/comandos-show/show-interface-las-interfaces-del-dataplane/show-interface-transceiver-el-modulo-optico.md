# show interface transceiver: el módulo óptico

Esta página muestra cómo leer el módulo óptico de cada puerto: quién lo fabricó, cuánta luz llega y si algún valor pasó los límites. Úsela cuando un enlace óptico tiene errores, cae solo o no levanta.


:::info
**En pocas palabras:** `show interface <nombre> transceiver` lee el módulo (SFP, SFP+, QSFP). Con **DDM** (el diagnóstico que graba el módulo), muestra temperatura, tensión, corriente del láser y potencias de TX y RX, junto a los límites **que graba el propio módulo**, y dice si pasó alguno. Es la misma lectura que da el switch del otro lado.

:::

# Los comandos

```
show interface transceiver
show interface <nome> transceiver
```

El primero muestra todos los puertos; el segundo, uno solo. Es la misma lectura que da el `display transceiver ... verbose` del switch del otro lado, y es la que se compara con ella.

# Ejemplo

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

En este ejemplo, todo está `ok` menos la potencia de RX: −19,00 dBm está por debajo de la advertencia baja del módulo (−18,01 dBm). Llega poca luz.

# Cómo leerlo

## El encabezado

| Línea | Qué significa |
|-------|---------------|
| Primera línea | El tipo de módulo, el conector y la longitud de onda |
| `vendor`, `part`, `serial` | Quién lo fabricó, el modelo, la revisión, el número de serie y la fecha |
| `read from` | **De dónde** vinieron los bytes (abajo) |
| `ddm` | Cómo está calibrado el diagnóstico y si el RX es un promedio |

`read from`: en una placa del dataplane, la lectura es por el propio DPDK, sin sacar la placa del dataplane y sin detener el reenvío. En una placa de Linux (la de gestión, una placa *hot* en AF_XDP, un puerto af_packet), es por el host, como lee `ethtool -m`.

## La tabla de valores

| Línea | Qué mide |
|-------|----------|
| `temp (C)` | La temperatura del módulo |
| `voltage (V)` | La tensión de alimentación |
| `bias (mA)` | La corriente del láser |
| `tx power` | La luz que envía el módulo, en mW y en dBm |
| `rx power` | La luz que llega, en mW y en dBm |

* **La potencia viene en mW y en dBm**, con los límites en las dos unidades. Un receptor que lee 0 mW no tiene dBm: la línea dice `-inf`, y el estado `no light`. Quiere decir que no llega luz, no un nivel bajo.
* **El estado** es dónde está el valor frente a los límites del módulo: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Estar **exactamente** en el límite no es pasarlo, tal como lo marca el propio módulo.
* Un módulo que no graba límites (todos en cero) muestra `-` en las columnas y ningún estado, y no "todo en alarma".
* **Un QSFP** muestra los cuatro carriles: `bias1` a `bias4`, `tx1` a `tx4`, `rx1` a `rx4`.
* **Sin DDM, cable de cobre, jaula vacía:** cada uno dice lo que es, en una línea, en lugar de una tabla de ceros.
* **La calibración externa** (SFF-8472) se aplica: el módulo graba el conteo bruto del conversor y las constantes, y la pantalla muestra el valor ya calibrado.

# Cuando la lectura no ocurre

| Mensaje | Quiere decir |
|---------|--------------|
| `the card's driver cannot read a module` | Un driver sin acceso al módulo (virtio, por ejemplo) |
| `no module answered` | Jaula vacía, o un módulo que no responde |
| `unavailable` | Un dataplane que no es el build para el que se hizo el equipo; el equipo no lo intenta |

# El costo de la lectura

* El módulo se lee por I2C, y en el 82599 (X520) cada byte es una transacción de una fracción de milisegundo.
* El equipo lee la identidad y los límites una vez por minuto y, el resto de las veces, solo los 24 bytes de las lecturas.
* Dos pedidos en menos de 2 segundos (la pantalla y el SNMP, por ejemplo) cuestan una sola lectura.
* La lectura corre en el thread principal **sin detener los workers**: en un equipo con workers, el reenvío no lo nota. En un equipo sin workers, el thread principal es el que reenvía, y cada lectura lo ocupa durante algunos milisegundos.

# Las notas en `show interface`

Dos notas aparecen debajo de la lista de `show interface` cuando corresponden. Son notas, no errores: el puerto reenvía, y la nota dice dónde mirar.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

| Nota | Cuándo aparece |
|------|----------------|
| `rx power ... below its low warning` | La potencia de RX de un módulo pasó una de sus advertencias |
| `... failed their CRC` | Los errores de CRC de un puerto pasan del **0,01%** de las tramas recibidas desde que empezaron los contadores, y son por lo menos diez (para que un enlace que tuvo media docena al levantar no lo diga para siempre) |

**Por qué 0,01% ya es un problema.** La óptica y la fibra limpias no cuentan ningún error: la tasa de error especificada de un enlace de 10G es de 1 bit en 10¹², algunas tramas por día. Una tasa de ese tamaño es fibra, conector o módulo. El puerto que motivó esta nota contaba 0,58%: 58 veces por encima.

# Ver también

* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la visión general
* [show log: qué pasó en el equipo](/s/wiki-es/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) — el tipo `transceiver` registra módulos cambiados y RX más allá del umbral
