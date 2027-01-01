# Multi-tenant con VRF

Esta página muestra cómo atender a dos clientes que usan el **mismo rango de direcciones privadas** en el mismo equipo. Para quien hace mayoreo, reventa u opera CGNAT para más de un cliente.


:::info
**En pocas palabras:** cada cliente llega por una interfaz suya, en una **VRF** suya (una tabla de rutas separada, como un enrutador dentro del enrutador). Cada pool nombra la VRF que atiende. Las direcciones internas pueden repetirse entre VRF; las direcciones públicas, nunca.

:::

# El problema

Un proveedor no elige qué direcciones privadas entrega el CPE de sus clientes. Dos clientes en el mismo equipo van a usar `100.64.0.0/22`.

Antes de que un pool pudiera nombrar una VRF, no había nada que dijera a cuál de los dos pertenecía un paquete. La búsqueda devolvía el **primer** pool que reclamara la dirección: un cliente se traducía con el pool del otro, y el segundo pool no traducía nada.

# Cómo queda con VRF

Observe que los dos clientes tienen la misma dirección interna, pero llegan por interfaces y VRF diferentes, y salen por direcciones públicas diferentes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ca["Cliente A · VRF 1"]
        A["Suscriptor<br/><small>100.64.0.5</small>"]
    end
    subgraph cb["Cliente B · VRF 2"]
        B["Suscriptor<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool cliente-a: vrf 1<br/>pool cliente-b: vrf 2</small>"])
    I["Internet"]
    A -- "llega por la enp5s0" --> P
    B -- "llega por la enp6s0" --> P
    P -- "el cliente A sale por 200.150.0.16/30<br/>el cliente B sale por 200.150.0.32/30" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# Cómo configurar


1. Ponga la interfaz de cada cliente en su VRF y del lado de adentro del CGNAT, en un `commit` propio:

```
configure
 interface enp5s0
  vrf 1
  cgnat inside
  exit
 interface enp6s0
  vrf 2
  cgnat inside
  exit
 commit
```


2. Cree un pool por cliente, cada uno nombrando la VRF que atiende:

```
configure
 nat
  cgnat
   pool cliente-a
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.16/30
    vrf 1
    exit
   pool cliente-b
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.32/30
    vrf 2
    exit
   exit
  exit
 commit
```

| Campo | Qué define |
|-------|------------|
| `vrf <n>` | La VRF cuyos suscriptores atiende este pool |
| `outside-vrf <n>` | La VRF por donde sale el tráfico traducido, cuando difiere de la del suscriptor |


:::info
**La VRF tiene que existir antes que el pool que la nombra.** El dataplane rechaza un pool con `vrf` u `outside-vrf` de una tabla que todavía no tiene. Una VRF empieza a existir cuando se coloca una interfaz en ella. Por eso la interfaz va primero, en un `commit` propio.

:::


:::warning
`vrf` es un campo de **mapeo**: cambiarlo reconstruye el pool y tumba todas sus sesiones. Defínalo al crearlo, no después.

:::


:::info
**Si falta, el pool atiende todas las VRF.** Eso es lo que significa toda configuración escrita antes de que existiera el campo, y es una respuesta diferente de `vrf 0`.

:::

# Por dónde vuelve la respuesta

La sesión lleva la VRF en la que llegó el tráfico del suscriptor, y la respuesta se reenvía en ella.

Sin eso, la respuesta se consultaría en la **FIB** (la tabla de reenvío) de la interfaz por la que llegó, la externa. En un equipo en el que la interna y la externa son VRF diferentes, se descartaría por falta de ruta. El síntoma se lee como "el CGNAT no tradujo", cuando en realidad fue una consulta en la tabla equivocada.

El `outside-vrf` queda guardado **en la sesión**, no se lee del pool en cada paquete: la respuesta no puede cambiar durante la vida de una sesión.

# La superposición se rechaza, no se resuelve

Dos pools que reclaman la misma dirección interna no es algo que el camino de datos pueda resolver. Así que eso se **rechaza al crear el pool**, nombrando el pool con el que choca.

| El pool nuevo... | Resultado | Por qué |
|------------------|-----------|---------|
| No choca con ningún pool | Aceptado  | —       |
| Choca en el inside, con VRF distintas | Aceptado  | La VRF hace legítima la superposición |
| Choca en el inside, en la misma VRF | **Rechazado** | Los dos podrían responder por el mismo paquete |
| Choca en el inside, y uno de los dos atiende todas las VRF | **Rechazado** | Ídem    |
| Choca en el outside (dirección pública) | **Rechazado, sin importar la VRF** | El camino de vuelta encuentra el pool por la dirección pública y no tiene VRF para separar dos respuestas |

# Cómo saber si salió bien

```
show cgnat pool
```

Cada pool aparece con la línea `vrf` que lo separa del otro. Después, con tráfico de los dos clientes, tome una dirección pública y un puerto de cada pool y pregunte quién estaba detrás:

```
show cgnat translation 200.150.0.16 1024
show cgnat translation 200.150.0.32 1024
```

Como las direcciones públicas nunca se comparten entre pools, cada respuesta sale del pool correcto.


:::info
`show cgnat subscriber <endereço>` recibe solo la dirección interna, sin VRF. Con la misma dirección en dos VRF, responde por **uno** de los pools, no por los dos. No use esa pantalla para verificar la separación.

:::


:::success
Dos pools listados, cada uno con su VRF, y las consultas por la dirección pública de cada pool llegando al suscriptor del cliente correcto: los clientes están separados de verdad.

:::

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — `vrf` y `outside-vrf` entre los campos de mapeo
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) — la VRF resuelve el multi-tenant, no la capacidad
* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — por qué el índice del suscriptor es por pool
