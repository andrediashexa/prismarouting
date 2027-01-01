# Calidad del enlace: ver, medir el tiempo y verificar

Esta página muestra las pantallas de la calidad medida, dónde más seguirla (log, SNMP, API) y cuánto tarda el cambio de camino, medido en laboratorio.


:::info
**En pocas palabras:** `show quality` da el resumen de todos los túneles; `show tunnel tun<n>` dice por qué se degradó un túnel y qué hizo eso. El cambio tarda unos 10 segundos con `quality hold 5`.

:::

# Las pantallas

El resumen, un túnel por línea:

```
prisma> show quality
  tunnel  by       loss   latency   jitter  state
  tun0    stamp      0%   13.3 ms   4.1 ms  good
  tun1    stamp      0%   13.2 ms   4.1 ms  good
```

Un túnel degradado, por qué, y qué hizo eso:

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

| Dónde más mirar | Qué muestra |
|-----------------|-------------|
| `show bgp ipv4 unicast <prefijo>` | la ruta por el camino degradado con `localpref 99` |
| `show log kind quality` | cada degradación, cada vuelta y cada cambio de orden, con el motivo; y "every measured path is bad; traffic stays on the best of them" cuando todos están malos |
| SNMP            | la tabla `prPathQualityTable` de la PRISMA-ROUTING-MIB; la plantilla de Zabbix abre un problema para un camino degradado |
| API             | `ListTunnels` trae las cifras, el estado y el motivo; `TunnelConfig`, las sentencias |

# Cuánto tarda y cuánto cuesta

Medido en laboratorio, con una sucursal y un hub unidos por dos túneles sobre dos WAN, límites de pérdida 5 %, latencia 60 ms y jitter 30 ms, `quality hold 5`:

| Cambio | El tráfico cambió de camino después de |
|--------|----------------------------------------|
| \+80 ms en una WAN | 10,7 s: 4,8 s hasta que la media de los últimos 5 s pasó de 60 ms, los 5 s de espera, y 0,9 s hasta el enrutamiento y el dataplane |
| la WAN de vuelta a lo normal | 9,6 s                                  |
| 10 % de pérdida en una WAN | de 8,7 a 19,1 s: el 10 % de 50 sondas oscila, la media de 5 s a veces baja de 5 % y la espera vuelve a empezar |
| las dos malas, y la mejor pasa a ser la peor | 10,2 s                                 |

* **En el límite**: con la latencia puesta de modo que la media pasó de 60 ms en la mitad de las lecturas durante 90 s, el tráfico cambió de camino **una vez** y no volvió: la vuelta solo ocurre por debajo de 48 ms. Sin tiempo de espera y sin histéresis, oscila.
* **Precisión**: la sonda pasa por Linux en los dos extremos, y aun así quedó a menos de 2,1 ms de la ida y vuelta medida por el propio dataplane, frente a límites de decenas de milisegundos.
* **Costo**: 1 % de un núcleo para tres caminos.
* **Después de un reinicio**, todo camino empieza bueno y se mide de nuevo.

# Cómo saber si salió bien

* `show quality` en cada extremo: todos los caminos `good`, con cifras parecidas en los dos lados.
* `show tunnel tun0` muestra `STAMP` para un túnel hasta otro equipo Prisma e `ICMP echo` para uno de otro fabricante.
* `show log kind quality` vacío en un enlace estable. Un camino que entra y sale de la degradación pide un `quality hold` mayor o límites más holgados.

# Ver también

* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3): la visión general
* [Desvío de tráfico: cuando el túnel falla y cómo seguirlo](/s/wiki-es/doc/desvio-de-trafico-cuando-el-tunel-falla-y-como-seguirlo-EZ8slvf73t): la degradación también saca una regla de desvío del túnel
