# Política de enrutamiento (policy-options)

Esta es la referencia de `policy-options` en el `prismash`: cómo escribir las reglas que deciden qué rutas entran, cuáles salen y con qué atributos. Es para quien escribe filtros de BGP o decide qué entra en OSPF e IS-IS.


:::info
**En pocas palabras:** usted escribe la política una sola vez, con nombre, en el formato de Junos, y la aplica en tantos lugares como necesite. Una política es una lista de **terms**; cada term dice con qué tiene que coincidir la ruta (`from`), qué cambia en ella (`set`) y cómo termina la evaluación (`then`). En el `commit`, el equipo la traduce a lo que entiende el enrutamiento.

:::

# Los términos de esta página

* **Política** (`policy-statement`): un conjunto de reglas con nombre.
* **Term**: una regla dentro de la política. Los terms se leen en orden, como los ítems de una lista de verificación.
* **Prefix-list, community, as-path**: listas con nombre que los terms citan. Una **community** es una etiqueta numérica que lleva la ruta BGP; el **AS-path** es la lista de redes (AS) por donde pasó la ruta.
* **Cadena**: varias políticas aplicadas en el mismo lugar, una después de la otra.

# Un ejemplo completo

La política `SAIDA`, en la forma en que el equipo la guarda y en la que usted puede escribirla o pegarla:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

Qué hace:


1. `prefix-list CLIENTES` guarda la red `203.0.113.0/24`.
2. `community MARCA` guarda la community `65000:100`.
3. `term 10`: la ruta `203.0.113.0/24` se acepta con el AS 65000 repetido dos veces en el camino (el **prepend**, que hace el camino más largo y menos preferido afuera).
4. `term 20`: una ruta con la community `MARCA` se rechaza.
5. Cualquier otra ruta no la decide ningún term y recibe el **comportamiento por defecto del lugar** donde se aplica la política (abajo).

Para aplicarla a lo que se anuncia a un vecino BGP: `neighbor 10.0.0.2 export SAIDA` en la familia de direcciones (vea [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md)).

# El camino de una ruta por la política

Observe en el diagrama que el primer term que acepta o rechaza termina todo, y que la ruta que nadie decidió pasa a la política siguiente y, al final, al comportamiento por defecto del lugar.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    R["Llega la ruta<br/><small>203.0.113.0/24</small>"]
    subgraph A["Política BOGONS"]
        A1["term 10"]
        A2["term 20"]
    end
    subgraph B["Política CLIENTES"]
        B1["term 10"]
    end
    D["Por defecto del lugar<br/><small>BGP: acepta<br/>OSPF/IS-IS: no exporta</small>"]
    OK(["Aceptada, con los set"])
    NO(["Rechazada"])
    R --> A1
    A1 -- "no coincidió" --> A2
    A1 -- "coincidió: then reject" --> NO
    A2 -- "coincidió: then next policy" --> B1
    A2 -- "nadie decidió" --> B1
    B1 -- "coincidió: then accept" --> OK
    B1 -- "nadie decidió<br/>y sin default-action" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class OK prisma
    class D ext
```

# La ruta que ningún term decidió

El comportamiento por defecto depende de dónde se usa la política, como en Junos:

| Dónde se aplica la política | Ruta que ningún term aceptó ni rechazó |
|-----------------------------|----------------------------------------|
| `import` o `export` en un vecino BGP | **aceptada**                           |
| `export` hacia OSPF o IS-IS | **no exportada**                       |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **aceptada**: anunciada, o instalada   |
| `fib-policy`                | **instalada**                          |
| `default-originate policy`, `default-information originate ... policy` | **no cuenta**: sin un term que acepte, el default no se origina |
| `suppress-policy`           | **no suprimida**                       |
| las dos políticas de `advertise` | **fuera**: no se anuncia ni cuenta como presente |
| `vrf-import ... policy`     | **no importada**: la VRF solo recibe lo que un term aceptó |

* **Para rechazar el resto en BGP:** use `default-action reject` en la política, o termine con un term sin `from` y con `then reject`.
* **Para exportar el resto a un IGP:** use `default-action accept`, o un term sin `from` y con `then accept`.
* **En una cadena:** la ruta que ningún term de una política decidió pasa a la siguiente. El `default-action` de una política, cuando existe, decide allí mismo.

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [policy-options: niveles, listas y communities](/s/wiki-es/doc/policy-options-niveles-listas-y-communities-WPP1WXlrUE) | Los prompts, las listas de prefijos, las communities, los as-paths y el `default-action` |
| [policy-options: las condiciones from](/s/wiki-es/doc/policy-options-las-condiciones-from-64KfByu9ZO) | Todo lo que un term puede exigir de la ruta, y cómo se combinan las condiciones |
| [policy-options: set, then y no](/s/wiki-es/doc/policy-options-set-then-y-no-JvLItwO9hC) | Qué cambia un term en la ruta y cómo termina |
| [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) | BGP, OSPF, IS-IS, FIB y VRF; `show policy` y `test policy` |
| [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6) | Los rechazos, uno por uno, y qué hacer |

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, peer groups y familias de direcciones, donde se aplican `import` y `export`
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — OSPF e IS-IS, y las route-maps y listas escritas en la forma del propio enrutamiento
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo llega la política al enrutamiento y cómo deshacer
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — `show policy` junto a los demás
