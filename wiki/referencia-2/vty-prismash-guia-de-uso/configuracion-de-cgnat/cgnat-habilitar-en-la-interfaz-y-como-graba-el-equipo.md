# CGNAT: habilitar en la interfaz y cómo graba el equipo

Esta página muestra cómo decirle al equipo por qué puerto llegan los suscriptores y por cuál sale el tráfico traducido. Muestra también cómo aparece el bloque de CGNAT cuando usted lee la configuración.


:::info
**En pocas palabras:** el lado del CGNAT es una propiedad de la interfaz. Usted escribe `cgnat inside` en el puerto de los suscriptores y `cgnat outside` en el puerto de salida, dentro del bloque de cada interfaz.

:::

# Los dos lados

Observe en el dibujo que el tráfico entra por el puerto `inside` con dirección privada y sale por el puerto `outside` ya con dirección pública.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        A["Suscriptores<br/><small>100.64.0.0/22</small>"]
    end
    subgraph caixa["Equipo Prisma"]
        I["enp1s0<br/><small>cgnat inside</small>"]
        P(["<b>CGNAT</b><br/><small>pool residencial</small>"])
        O["enp2s0<br/><small>cgnat outside</small>"]
    end
    subgraph inet["Internet"]
        S["Sitios"]
    end
    A -- "llegan con dirección privada" --> I
    I -- "entra en el pool" --> P
    P -- "sale con dirección pública" --> O
    O -- "203.0.113.0/28" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

* `inside` es el puerto por donde llegan los suscriptores.
* `outside` es el puerto por donde sale el tráfico traducido.

# Ejemplo completo

```
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```


1. `interface enp1s0` entra en el bloque del puerto de los suscriptores; `cgnat inside` marca el lado interno.
2. `interface enp2s0` entra en el bloque del puerto de salida; `cgnat outside` marca el lado externo.
3. Aplique con `commit` (desde cualquier nivel).

| Comando (en el bloque de la interfaz) | Qué hace |
|---------------------------------------|----------|
| `cgnat inside`                        | los suscriptores llegan por este puerto |
| `cgnat outside`                       | el tráfico traducido sale por este puerto |
| `no cgnat`                            | saca la interfaz del CGNAT |

# La forma antigua sigue aceptada

La forma antigua, `interface enp1s0 inside` dentro de `nat` / `cgnat`, sigue aceptada, para que los procedimientos y scripts ya escritos sigan funcionando. El equipo avisa dónde pasa a aparecer la línea:

```
prisma# [edit nat / cgnat] interface enp1s0 inside
  note: kept as 'cgnat inside' in the block of interface enp1s0
```

Un archivo guardado por una versión anterior, con las líneas dentro de `cgnat`, se lee normalmente. El próximo `save` graba cada una en el bloque de su interfaz.


:::info
**La placa que va al dataplane no se elige aquí.** Se nombra en `system` > `dataplane` > `interface <placa>`, y `show hardware` marca cuál de ellas lleva la ruta por defecto — el camino por donde se gestiona el equipo. Nombrar esa placa se acepta, y el `commit` dice si la entrega corta la sesión en la que usted está. En un equipo de una sola placa, la dirección de gestión pasa junto al par que mantiene el dataplane. El paso a paso está en [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

:::

# Cómo graba el equipo

`show running-config`, `show configuration` y el archivo que graba el `save` traen el bloque entero, tal como se escribe:

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
! interfaces
interface enp1s0
 cgnat inside
 exit
interface enp2s0
 cgnat outside
 exit
```

* Dentro de `nat` / `cgnat` están los pools y, después de ellos, los ajustes globales.
* El lado de cada interfaz aparece en su bloque, junto con la dirección, la descripción y el MTU. Quien lee un puerto ve ahí mismo que los suscriptores llegan por él.

# Cómo saber si salió bien

Ejecute `show running-config` y verifique que `cgnat inside` aparece en el bloque del puerto de los suscriptores y `cgnat outside` en el del puerto de salida.

# Próximo paso

* [CGNAT: exportar el registro (IPFIX y syslog)](/s/wiki-es/doc/cgnat-exportar-el-registro-ipfix-y-syslog-yhWJdFYGfI)
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — la visión general
