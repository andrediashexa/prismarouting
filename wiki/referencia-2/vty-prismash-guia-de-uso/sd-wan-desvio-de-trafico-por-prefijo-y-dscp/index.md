# SD-WAN: desvío de tráfico por prefijo y DSCP

Esta página muestra cómo enviar por un túnel elegido el tráfico de una LAN que va a un prefijo, que lleva una marca DSCP, o las dos cosas: la voz por un enlace, un sitio por otro. El resto sigue donde lo manda la tabla de enrutamiento. Es para quien ya tiene túneles entre los sitios.


:::info
**En pocas palabras:** el bloque `traffic-steering` pasa por encima de la tabla de enrutamiento solo para el tráfico que toma una regla. Cuando el túnel de la regla no puede llevarlo (se cayó, fue degradado por la calidad medida o su sesión BFD se cayó), el tráfico vuelve solo a donde lo manda la tabla de enrutamiento.

:::

**DSCP** es una marca en el encabezado IP que dice qué tipo de tráfico es; la voz suele venir marcada como `ef`. **BFD** es un protocolo que descubre en fracciones de segundo que el otro lado dejó de responder.

# Cómo funciona

El diagrama muestra la sucursal del ejemplo de abajo: el tráfico que llega por la LAN pasa por las reglas, y cada regla elige un túnel. Lo que ninguna regla toma sigue la tabla de enrutamiento.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph lan["LAN (interfaz ens20)"]
        U["Usuarios de la sucursal"]
    end
    P(["<b>Prisma</b><br/><small>traffic-steering<br/>verifica cada regla</small>"])
    subgraph saidas["Por dónde sale el paquete"]
        T0["tun0<br/><small>túnel hacia la casa matriz</small>"]
        T1["tun1<br/><small>túnel hacia la sucursal B</small>"]
        RT["Tabla de enrutamiento<br/><small>el camino normal</small>"]
    end
    U -- "llegan los paquetes" --> P
    P -- "voz (EF) hacia 198.51.100.128/25<br/>regla VOZ-MATRIZ" --> T0
    P -- "voz (EF) hacia otro destino: VOZ<br/>203.0.113.0/24: FILIAL-B" --> T1
    P -- "el resto, o cuando<br/>el túnel no puede llevarlo" --> RT
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Ejemplo comentado

```
configure
 traffic-steering
  interface ens20
  rule FILIAL-B
   match destination 203.0.113.0/24
   via tun1
   exit
  rule VOZ
   match dscp ef
   via tun1
   exit
  rule VOZ-MATRIZ
   match destination 198.51.100.128/25
   match dscp ef
   via tun0
   exit
  exit
 commit
```

* `interface ens20`: las reglas valen para el tráfico que llega por la LAN `ens20`.
* `FILIAL-B`: todo lo que va a 203.0.113.0/24, con cualquier DSCP, sale por `tun1`.
* `VOZ`: todo paquete EF sale por `tun1`.
* `VOZ-MATRIZ`: un paquete EF hacia 198.51.100.128/25 sale por `tun0`.

# Las sentencias

| Sentencia | Dónde | Qué hace |
|-----------|-------|----------|
| `traffic-steering` | modo de configuración | el nivel; `no traffic-steering` quita el bloque entero |
| `interface <interface>` | dentro de él | una LAN en la que valen las reglas, para el tráfico que llega por ella; se puede repetir |
| `rule <nombre>` | dentro de él | una regla, creada al entrar en ella: 1 a 32 letras, dígitos, `.`, `_` o `-` |
| `match destination <prefijo>` | dentro de la regla | el prefijo de destino que toma, IPv4 o IPv6; sin ella, cualquier destino |
| `match dscp <valor>` | dentro de la regla | la marca DSCP que toma: 0 a 63, `ef`, `af11` a `af43`, `cs0` a `cs7` o `default`; los dos bits de ECN no se leen; sin ella, cualquier DSCP |
| `via tun<n>` | dentro de la regla | el túnel por donde sale su tráfico |

Cada sentencia se quita con `no` delante: `no interface <interface>`, `no rule <nombre>`, y dentro de la regla `no match destination`, `no match dscp`, `no via`.

# Cómo decide el equipo

* **El prefijo más específico decide entre las reglas**, como en todo router. En el ejemplo, un paquete EF hacia 198.51.100.200 sale por tun0 (el /25 de VOZ-MATRIZ), cualquier otro EF por tun1 (VOZ), y cualquier cosa hacia 203.0.113.0/24 por tun1, con cualquier DSCP (FILIAL-B).
* **El tráfico del propio equipo se queda donde está.** Un paquete hacia una dirección del equipo, o hacia una subred a la que está conectado, nunca se desvía, aunque haya una regla para cualquier destino.
* **IPv4 e IPv6.** Una regla con destino desvía la familia del destino; una regla solo con DSCP desvía cada familia en la que el túnel tiene dirección.

# Lo que rechaza el `commit check`

Antes de tocar el dataplane, el `commit check` rechaza:

* una regla que no toma nada (sin destino y sin DSCP), o sin túnel;
* un túnel que la configuración no tiene, o sin dirección de la familia de la regla;
* dos reglas con el mismo match (`dscp ef` y `dscp 46` son el mismo);
* una regla hacia un destino dentro de una subred conectada al equipo;
* una interfaz que es túnel, loopback o subinterfaz de VLAN, o que tiene CGNAT;
* interfaces en VRFs distintas, o el túnel de una regla en una VRF distinta de la de ellas;
* una VRF numerada de 2147483000 a 2147483646: son las tablas que usa el desvío.

# Próximo paso

[Desvío de tráfico: cuando el túnel falla y cómo seguirlo](/s/wiki-es/doc/desvio-de-trafico-cuando-el-tunel-falla-y-como-seguirlo-EZ8slvf73t)

# Ver también

* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3): la degradación que saca una regla del túnel
* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun): los túneles entre los sitios
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): los túneles
