# BGP: peer groups y rangos de escucha

Esta página muestra cómo configurar muchos vecinos parecidos de una vez (peer groups), cómo quitar un vecino y cómo un hub acepta sesiones de cualquier sucursal de un rango sin un `neighbor` para cada una.


:::info
**En pocas palabras:** un **peer group** es un molde: usted le da el AS y la política al grupo y los miembros los heredan. Un **rango de escucha** (`bgp listen range`) hace que el hub acepte sesiones abiertas desde cualquier dirección de un prefijo, como miembros de un grupo.

:::

# Peer groups

Cuarenta peerings no son cuarenta estrofas. Declare el grupo, asígnele el AS, y los miembros heredan:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```


1. `neighbor IX peer-group`: crea el grupo `IX`.
2. `neighbor IX remote-as 65100`: el AS vale para todos los miembros.
3. Las dos últimas líneas colocan dos vecinos en el grupo.

Al completar `neighbor` con TAB, el equipo muestra los vecinos que existen con el AS del otro lado al costado, y marca qué nombres son grupos: un grupo no es un router, y buscarlo como si lo fuera cuesta tiempo.

# Quitar un vecino

`no neighbor <vecino>` quita el vecino entero, en un solo commit: primero sus sentencias en cada familia de direcciones, al final el `remote-as` y la pertenencia a un peer group.

* Un peer group que algún miembro todavía cita se rechaza, con los miembros: el enrutamiento se llevaría los miembros junto con el grupo.
* También se rechaza un grupo que un rango de escucha todavía cita (abajo), con el rango.
* El `no` vale en el bloque en que se escribe: la misma dirección en `router bgp 65000` y en `router bgp 65000 vrf red` son dos vecinos.

# Aceptar vecinos de un rango

Un hub con una sesión por sucursal necesitaría un `neighbor` por sucursal, escrito en el hub cada vez que se agrega una. Un **rango de escucha** (*listen range*) lo invierte. Observe en el diagrama que quien abre la sesión es la sucursal, y el hub solo acepta:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph fil["Sucursales en 10.255.1.0/24"]
        F1["Sucursal 1<br/><small>10.255.1.2</small>"]
        F2["Sucursal 2<br/><small>10.255.1.6</small>"]
    end
    H(["<b>Prisma (hub)</b><br/><small>bgp listen range<br/>10.255.1.0/24</small>"])
    G["Peer group SPOKES<br/><small>AS, BFD, timers y política</small>"]
    F1 -- "abre la sesión" --> H
    F2 -- "abre la sesión" --> H
    H -- "cada sesión aceptada<br/>pasa a ser miembro" --> G
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class H prisma
```

La sesión aceptada pasa a ser miembro del peer group: toma el AS, el BFD, los timers y la política del grupo.

```
router bgp 4200000001
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  neighbor SPOKES maximum-prefix 100
  exit-address-family
 exit
```

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `bgp listen range <prefijo> peer-group <grupo>` | Acepta sesiones de cualquier dirección del prefijo, como miembros del grupo. IPv4 o IPv6. Puede repetirse. | ninguno     |
| `bgp listen limit <1-65535>` | El máximo de sesiones que todos los rangos juntos pueden tener. La siguiente se rechaza. | 100         |

* `remote-as external` en el grupo acepta el AS que anuncie la sucursal, siempre que no sea el de este equipo.
* El hub nunca abre estas sesiones: cada sucursal configura el hub como un vecino común.
* El TAB completa el nombre del grupo después de `peer-group`.

## Lo que rechaza el `commit check`

Antes de tocar el enrutamiento:

* un rango cuyo grupo no fue declarado, o no tiene `remote-as`: las sesiones toman el AS de él;
* un prefijo con bits de host, como `10.9.9.1/24`: el enrutamiento guardaría `10.9.9.0/24`, y el equipo dice que se escriba así;
* dos rangos del mismo router que se superponen: una dirección pertenece a un solo rango.

# Cómo saber si salió bien

En `show bgp summary`, una sesión aceptada de un rango aparece marcada con `*`, y una última línea cuenta esas sesiones contra el límite (vea [BGP: leer la sesión cuando algo está mal](/s/wiki-es/doc/bgp-leer-la-sesion-cuando-algo-esta-mal-jTI3yg5x9R)).

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — la visión general
* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — un diseño completo con rangos de escucha, BFD, dos hubs y la política que separa el overlay
