# Ver la tabla de rutas y los daemons

Esta página muestra cómo ver lo que el equipo reenvía de verdad, y qué programas de enrutamiento están corriendo. Úsela cuando el tráfico no pasa y la ruta "parece estar ahí".


:::info
**En pocas palabras:** use `show route`, no `show ip route`. `show route` responde por la tabla que reenvía paquetes (la del VPP). `show ip route` responde por la tabla del FRR, que puede estar correcta mientras el equipo descarta el tráfico. Para comparar las dos, `show route verbose`.

:::

# Tres tablas, una que reenvía

Tres tablas guardan rutas en este equipo, y solo una reenvía paquetes. La **RIB** es la lista de rutas que decidió el enrutamiento; la **FIB** es la tabla que se usa para reenviar.

Observe en el dibujo que cada comando le pregunta a una tabla diferente, y que la ruta necesita atravesar dos copias hasta llegar a quien reenvía.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Dentro del equipo"]
        F["RIB del FRR<br/><small>lo que decidió el enrutamiento</small>"]
        K["FIB del kernel<br/><small>lo que instaló el FRR</small>"]
        V(["<b>FIB del VPP</b><br/><small>lo que reenvía paquetes</small>"])
    end
    A["show ip route"]
    B["show route"]
    F -- "el FRR la instala<br/>en Linux" --> K
    K -- "copiada al dataplane<br/>(netlink / linux_nl)" --> V
    A -. "pregunta aquí" .-> F
    B -. "pregunta aquí" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class V prisma
```

# Qué comando usar

| Comando | Responde a partir de | Úselo cuando |
|---------|----------------------|--------------|
| `show route` | **FIB del VPP**      | es la pregunta normal: qué reenvía este equipo |
| `show route verbose` | las dos, comparadas  | el tráfico no pasa y la ruta "está ahí" |
| `show route <prefijo>` | las dos, para un destino | investigar un destino específico |
| `show ip route` | RIB del FRR (pasado al `vtysh`) | verificar lo que decidió el FRR, no lo que hace el equipo |

# Ejemplo

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

Las columnas tienen el ancho de lo que el equipo tiene de verdad. Cuando una ruta no cabe en la consola — un prefijo IPv6 largo, por ejemplo —, cada ruta se vuelve un pequeño bloque, con `via:`, `on:` y `kind:` en líneas propias, en lugar de una tabla que la terminal cortaría por la mitad.


:::warning
`show ip route` responde por la tabla del FRR. En un equipo que está descartando el tráfico, la ruta aparece **presente y correcta** ahí — porque quien reenvía es la FIB del VPP, y la respuesta del FRR no dice nada sobre si la ruta llegó allí.

Cuando el tráfico no pasa y la ruta parece correcta, use `show route verbose`: compara las dos y marca dónde no coinciden.

:::

# Cómo leer la comparación

La columna VPP dice lo que el VPP **tiene** — `forward`, `connected`, `local`, `neighbour`, `drop` o `absent` — y no sí/no. Un prefijo que el VPP descarta a propósito y uno del que nunca oyó hablar son situaciones diferentes, con causas diferentes.

Las direcciones locales y las rutas por interfaces que el VPP no posee — la de gestión, por ejemplo — **no** se marcan como discrepancia. Están en el FRR y ausentes de la FIB correctamente y para siempre.

# Qué daemons corren

Cada protocolo es un programa (daemon) separado del FRR:

| Daemon | Cuándo corre |
|--------|--------------|
| `zebra`, `mgmtd`, `staticd` | suben siempre |
| `bgpd`, `ospfd`, `ospf6d`, `isisd` | los habilita el instalador — el paquete de Debian los trae desactivados, y un equipo instalado sin esto ofrecía los protocolos en la VTY sin correr ninguno |
| `bfdd` (sesiones BFD) | lo activa el propio contenedor de enrutamiento al subir; por eso llega también con una actualización de corrección, pero solo a partir del próximo reinicio |

`commit check` rechaza un `router <protocolo>` cuyo daemon no está arriba:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

El autotest del arranque informa cuáles están respondiendo.

# Próximo paso

* [Tres trampas de enrutamiento](/s/wiki-es/doc/tres-trampas-de-enrutamiento-aB89pbq8bk)
