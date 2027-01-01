# Par VRRP: cómo funciona el enrutador virtual

Esta página muestra la configuración de un par activo/standby y explica cada decisión que hay en ella. Para quien va a montar o revisar un par.


:::info
**En pocas palabras:** cada equipo tiene un **enrutador virtual VRRP** en cada lado (interno y público), con el mismo `vrid` y prioridades diferentes. El equipo con mayor prioridad retiene la dirección y la MAC virtuales. El `track` baja la prioridad cuando el otro lado pierde el cable.

:::

# La configuración

Activo/standby con VRRP en los dos lados, público e interno, **sin** sincronización de sesiones. Es honesto sobre lo que entrega: no preserva conexiones, preserva direcciones.

En cada equipo, un enrutador virtual por lado. El `**vrid**` (el número que identifica al enrutador virtual) es el mismo en los dos equipos; la prioridad es diferente:

```
interface enp1s0
 ipv4 address 100.64.3.252/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp2s0 decrement 150
 exit
interface enp2s0
 ipv4 address 200.150.0.11/24
 cgnat outside
 vrrp 2 address 200.150.0.254
 vrrp 2 priority 200
 vrrp 2 track enp1s0 decrement 150
 exit
```

| Línea | Qué hace |
|-------|----------|
| `ipv4 address ...` | La dirección **propia** de este equipo en ese puerto |
| `vrrp 1 address 100.64.3.254` | La dirección virtual que los suscriptores usan como gateway |
| `vrrp 1 priority 200` | La prioridad de este equipo; el de mayor prioridad queda activo |
| `vrrp 1 track enp2s0 decrement 150` | Si `enp2s0` cae, la prioridad baja 150 |
| `vrrp 2 ...` en `enp2s0` | Lo mismo del lado público: la dirección hacia donde el tránsito envía el pool |

En el otro equipo, sus propias direcciones y una prioridad menor (100, por ejemplo). Los suscriptores apuntan a `100.64.3.254` y el tránsito envía el pool a `200.150.0.254`. Son direcciones que **ninguno de los dos** tiene como dirección propia.

# Por qué VRRP corre en el dataplane

Esta es la decisión central. FRR trae VRRP, y `keepalived` era la otra alternativa. Los dos corren en Linux, que en este equipo es el par `linux_cp`. Pero los paquetes no pasan por ese par: pasan por la interfaz del dataplane.

Un par montado en Linux movería la dirección y dejaría la tabla de reenvío y el CGNAT en el equipo que murió. Por eso el equipo usa el plugin VRRP del propio VPP, cargado en todo equipo.

# La MAC virtual: el CPE no necesita saber nada

Quien asume la dirección asume también la MAC `00:00:5e:00:01:<vrid>` y envía un **ARP gratuito** (un aviso en la red local: "esta dirección ahora está aquí"). El CPE sigue enviando a la misma MAC, y la trama pasa a llegar al otro equipo.

Observe en la conversación de abajo una conmutación causada por un uplink desconectado: el `track` baja la prioridad del activo, y el compañero asume sin que el CPE cambie nada.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant C as CPE del suscriptor
    participant A as Prisma A (prioridad 200)
    participant B as Prisma B (prioridad 100)
    A->>B: Anuncio VRRP: estoy activo, prioridad 200
    Note over A: El uplink cae. El track baja la prioridad a 50
    A->>B: Anuncio VRRP: prioridad 50
    Note over B: 100 es mayor que 50: B asume
    B->>C: ARP gratuito: 100.64.3.254 ahora está aquí
    C->>B: Sigue enviando a la misma MAC virtual
```

# Próximo paso

* [Par VRRP: IPv6, track, ping y cambios](/s/wiki-es/doc/par-vrrp-ipv6-track-ping-y-cambios-JUokzQxyae)
