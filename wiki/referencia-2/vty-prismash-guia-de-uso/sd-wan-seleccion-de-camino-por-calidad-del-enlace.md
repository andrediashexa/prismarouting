# SD-WAN: selección de camino por calidad del enlace

Cómo hacer que la caja mida la pérdida, la latencia y el jitter de cada túnel y saque el tráfico de un camino malo antes de que caiga, de vuelta cuando se recupera, sin oscilar en el límite. Para quien ya tiene una sucursal unida al hub por dos o más túneles con eBGP.


:::info
Esta página parte del diseño de la página *SD-WAN: hub y sucursales con BGP*: túneles, eBGP con un AS por sitio y la política `OVERLAY-IN`/`OVERLAY-OUT`. El BFD sigue diciendo cuándo un camino está **muerto**; la calidad solo ordena los caminos que están **vivos**.

:::

## El diseño

```mermaid
flowchart LR
    P["sondas en cada camino"] --> M["pérdida, latencia, jitter"]
    M --> J{"¿dentro de los<br/>límites?"}
    J -- "no, durante el tiempo de espera" --> D["las rutas del camino<br/>pierden preferencia"]
    J -- "sí, bajo el límite menos la histéresis,<br/>durante el tiempo de espera" --> R["preferencia de vuelta"]
    D --> C["prepend y una comunidad<br/>piden lo mismo al otro extremo"]
```

* **Un camino es un túnel.** Una sucursal con dos WAN tiene un túnel por WAN hasta el hub; cada uno se mide por separado.
* **Medido todo el tiempo**: una sonda cada 100 ms, y las cifras son las de los últimos 5 segundos (50 sondas: una perdida es 2 %).
* **Nada se retira.** Un camino malo sigue llevando tráfico cuando no hay otro mejor, y con todos malos el tráfico queda en el menos malo.

## 1. Medir un túnel

En la sucursal, en cada túnel hasta el hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

| Sentencia | Qué hace | Por defecto |
|-----------|----------|-------------|
| `quality probe stamp` | mide con STAMP (RFC 8762): ida y vuelta, y la pérdida y el jitter de **cada sentido**. Para una caja Prisma en el otro extremo | no medido   |
| `quality probe icmp` | mide con ping (ICMP echo): **solo ida y vuelta**, sin cifra de un sentido. Para un router de otro fabricante | no medido   |
| `... destination <dirección>` | adónde van las sondas; sin ella, el otro extremo del /30 o /31 del túnel | el otro extremo |
| `quality threshold loss <1-100>` | la pérdida por encima de la cual el camino es malo, en % | ninguno     |
| `quality threshold latency <1-60000>` | la media de ida y vuelta, en ms | ninguno     |
| `quality threshold jitter <1-60000>` | la diferencia media entre dos idas y vueltas seguidas, en ms | ninguno     |
| `quality hold <0-3600>` | segundos que el camino tiene que estar malo - o bueno de nuevo - antes de cambiar | 10          |
| `quality hysteresis <0-90>` | cuánto por debajo de cada límite, en %, tiene que estar el camino para volver | 20          |

Los tres límites pueden ir en una línea o en líneas separadas, y cualquiera puede faltar. Sin ningún límite el túnel se **mide y nunca se degrada**: sirve para mirar antes de decidir las cifras.

**Toda caja responde STAMP en todo túnel**, sola: el hub no necesita configuración para que la sucursal lo mida, y al revés. Un equipo de otro fabricante que hable STAMP o TWAMP Light también recibe respuesta, en un túnel. En la WAN, nunca.

El `commit check` rechaza sentencias `quality` sin `quality probe`, y un túnel sin dirección adonde sondear (un /24 sin `destination`). Avisa cuando una sesión BGP por el túnel no tiene política de importación: es por ella que la degradación llega a las rutas.

## 2. Lo que un camino degradado hace en el enrutamiento

Los caminos degradados quedan en orden, del menos malo al peor:

|     | Rutas aprendidas por el camino | Rutas anunciadas por el camino |
|-----|--------------------------------|--------------------------------|
| el menos malo | `local-preference 99`          | el AS de la caja repetido una vez, comunidad `65535:0` |
| el siguiente | 98                             | dos veces, `65535:0`           |

Todo por debajo del 100 por defecto: un camino bueno gana a uno degradado, y entre dos degradados gana el menos malo. **Con todos los caminos malos, el tráfico queda en el mejor de ellos.** Dos degradados solo cambian de lugar cuando el segundo está mejor que el primero por más que la histéresis, durante el tiempo de espera.

`65535:0` es la comunidad GRACEFUL_SHUTDOWN (RFC 8326), la que pide "prefiera otra ruta a esta": una caja Prisma - y todo FRR - en el otro extremo baja la ruta a `local-preference 0` sola; otros fabricantes lo hacen con una línea de política. Un router que ignore la comunidad todavía ve el AS path más largo. **Un router de otro fabricante que ignore las dos cosas puede devolver el tráfico por el camino malo**: cada extremo elige el camino por el que envía.

* **En un hub que acepta las sucursales por un rango de escucha**, la degradación vale solo para lo que el hub aprende: el BGP no tiene cómo cambiar lo que se anuncia a un vecino de un rango por separado. La propia sucursal mide el mismo camino y corrige lo que el hub devuelve. La pantalla lo dice debajo del camino.
* La degradación se hace con route-maps que la caja crea y que se leen en el enrutamiento (`show bgp`), pero **no es configuración**: `show running-config` y `save` nunca los muestran, y un `commit` en medio de una degradación no la deshace.

## 3. Ver

```
prisma> show quality
  tunnel  by       loss   latency   jitter  state
  tun0    stamp      0%   13.3 ms   4.1 ms  good
  tun1    stamp      0%   13.2 ms   4.1 ms  good
```

Un túnel degradado, por qué, y lo que eso hizo:

```
prisma> show tunnel tun0
  ...
    quality       probe stamp to 10.255.1.1
                  STAMP (RFC 8762), round trip and each direction
    thresholds    loss 5%, latency 60 ms, jitter 30 ms; hold 5 s, hysteresis 20%
    measured      loss 0%, latency 92.5 ms, jitter 3.5 ms (50 probes)
    each way      out: loss 0%, jitter 4.0 ms; back: loss 0%, jitter 3.4 ms
    path          DEMOTED 1 s ago: latency 92.6 ms over 60 ms
    routes        learned over it: local-preference 99
                  announced over it: prepended 1x, community 65535:0
```

Medido por ICMP, la pantalla dice que no hay cifra de un sentido:

```
prisma> show tunnel tun2
  ...
    quality       probe icmp to 10.255.3.2
                  ICMP echo, round trip only: no one-way figure
```

* `show bgp ipv4 unicast <prefijo>`: la ruta por el camino degradado con `localpref 99`.
* `show log kind quality`: cada degradación, cada vuelta y cada cambio de orden, con el motivo; y "every measured path is bad; traffic stays on the best of them" cuando todos están malos.
* SNMP: la tabla `prPathQualityTable` de la PRISMA-ROUTING-MIB, y la plantilla de Zabbix abre un problema para un camino degradado.
* API: `ListTunnels` trae las cifras, el estado y el motivo; `TunnelConfig` las sentencias.

## Lo que cuesta y cuánto tarda

Medido en laboratorio, con una sucursal y un hub unidos por dos túneles sobre dos WAN, límites de pérdida 5 %, latencia 60 ms y jitter 30 ms, `quality hold 5`:

| Cambio | El tráfico cambió de camino después de |
|--------|----------------------------------------|
| \+80 ms en una WAN | 10,7 s: 4,8 s hasta que la media de los últimos 5 s pasó de 60 ms, los 5 s de espera, y 0,9 s hasta el enrutamiento y el dataplane |
| la WAN de vuelta a lo normal | 9,6 s                                  |
| 10 % de pérdida en una WAN | de 8,7 a 19,1 s: el 10 % de 50 sondas oscila, la media de 5 s a veces baja de 5 % y la espera vuelve a empezar |
| las dos malas, y la mejor pasa a ser la peor | 10,2 s                                 |

* **En el límite**: con la latencia puesta de modo que la media pasó de 60 ms en la mitad de las lecturas durante 90 s, el tráfico cambió de camino **una vez** y no volvió - la vuelta solo ocurre por debajo de 48 ms. Sin tiempo de espera y sin histéresis, oscila.
* **Precisión**: la sonda pasa por Linux en los dos extremos, y aun así quedó a menos de 2,1 ms de la ida y vuelta medida por el propio dataplane, frente a límites de decenas de milisegundos.
* **Costo**: 1 % de un núcleo para tres caminos.

Tras un reinicio, todo camino empieza bueno y se mide de nuevo.

# Cómo comprobar

* `show quality` en cada extremo: todos los caminos `good`, con cifras parecidas en los dos lados;
* `show tunnel tun0` muestra `STAMP` para un túnel hasta otra caja Prisma e `ICMP echo` para uno de otro fabricante;
* `show log kind quality` vacío en un enlace estable - un camino que entra y sale de la degradación pide un `quality hold` mayor o límites más holgados.

# Vea también

* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — el diseño en que se apoya esta página
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — los túneles
* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — la política de importación por la que pasa la degradación
