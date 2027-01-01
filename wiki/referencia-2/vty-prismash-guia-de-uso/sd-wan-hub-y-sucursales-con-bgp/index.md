# SD-WAN: hub y sucursales con BGP

Esta página muestra cómo unir una casa matriz y sus sucursales por túneles con eBGP y BFD, con dos hubs. Es para quien diseña y configura el hub y las sucursales; las sucursales pueden ser equipos Prisma o routers de otro fabricante.


:::info
**En pocas palabras:** cada sitio tiene un AS privado y habla eBGP con los dos hubs por túneles. Una sucursal llega a otra a través del hub. La pérdida de un túnel o de un hub mueve el tráfico en menos de un segundo (gracias al BFD). Una política impide que algo pase entre la red de dentro de los túneles y la red de los proveedores.

:::

Esta página supone que los túneles existen. Cómo se hace un túnel está en [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) y [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0); los comandos de BGP, uno por uno, están en [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx).

Algunos términos:

* **Hub**: el sitio central (la casa matriz), adonde llegan los túneles de las sucursales.
* **eBGP**: BGP entre sistemas autónomos (AS) distintos.
* **BFD**: protocolo que descubre en fracciones de segundo que el otro lado dejó de responder.

# El diseño

Observe que cada sucursal tiene un túnel hacia cada hub, y que solo el hub A habla con el proveedor en este ejemplo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    ISP["Proveedor<br/><small>192.0.2.254, AS 64500</small>"]
    subgraph hubs["Casa matriz: dos hubs"]
        HA(["<b>Hub A, principal</b><br/><small>AS 4200000001</small>"])
        HB(["<b>Hub B, respaldo</b><br/><small>AS 4200000002<br/>anuncia con prepend</small>"])
    end
    subgraph filiais["Sucursales"]
        B1(["<b>Sucursal 1, Prisma</b><br/><small>AS 4200000011</small>"])
        B2["Sucursal 2, otro fabricante<br/><small>AS 4200000012</small>"]
    end
    ISP -- "eBGP fuera de los túneles:<br/>nada del overlay pasa" --- HA
    B1 == "túnel: eBGP + BFD" ==> HA
    B2 == "túnel: eBGP + BFD" ==> HA
    B1 -. "túnel de respaldo" .-> HB
    B2 -. "túnel de respaldo" .-> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class HA,HB,B1 prisma
    class ISP ext
```

* **Un AS privado por sitio**, del rango 4200000000-4294967294 (RFC 6996), y **eBGP** en todo túnel. Todo fabricante lo habla, corre sobre cualquier túnel porque es unicast, y el propio AS path impide bucles a través de los hubs.
* **BFD en toda sesión**, para que un camino muerto se descubra en menos de un segundo, y no al final del hold time de BGP.
* **El hub no nombra ninguna sucursal.** Acepta toda sesión que venga de las direcciones de los túneles, por un *rango de escucha*; agregar una sucursal solo toca la sucursal.
* **El hub A es el principal**: el hub B anuncia con su AS repetido una vez (*prepend*), así que los dos sentidos prefieren el hub A, y el hub B solo lleva tráfico cuando el hub A no puede.

# Las direcciones del ejemplo

| Sitio | AS  | LAN | Direcciones de los túneles |
|-------|-----|-----|----------------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, un /30 por sucursal (el hub es `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, de la misma forma |
| Sucursal 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 hacia el hub A, 10.255.2.2 hacia el hub B |
| Sucursal 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 hacia el hub A, 10.255.2.6 hacia el hub B |

# Los pasos, en orden

| Página | Qué responde |
|--------|--------------|
| [Hub y sucursales: la política que separa el dentro y el fuera](/s/wiki-es/doc/hub-y-sucursales-la-politica-que-separa-el-dentro-y-el-fuera-NLVNblPC78) | La política que se escribe en todo equipo, y qué cambia en una sucursal y en el hub B |
| [Hub y sucursales: configurar el hub y las sucursales](/s/wiki-es/doc/hub-y-sucursales-configurar-el-hub-y-las-sucursales-xvzAWyqg0Z) | El BGP del hub, de una sucursal Prisma y qué pedirle a una sucursal de otro fabricante |
| [Hub y sucursales: fallas, OSPF y cómo verificar](/s/wiki-es/doc/hub-y-sucursales-fallas-ospf-y-como-verificar-86QTCkeB4c) | Cuánto tráfico cuesta una falla, OSPF sobre túnel y qué mirar al final |

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): rangos de escucha, peer groups y cada sentencia de vecino
* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN): todo lo que acepta una política
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): los túneles y la VRF de underlay
* [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0): el túnel cifrado
* [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc): el túnel para un router de otro fabricante
* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3): medir pérdida, latencia y jitter de cada túnel y sacar el tráfico de un camino malo
