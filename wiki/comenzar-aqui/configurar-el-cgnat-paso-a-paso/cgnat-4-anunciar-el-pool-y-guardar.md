# CGNAT 4: anunciar el pool y guardar

Cuarto paso de la guía de CGNAT: hacer que internet sepa que el prefijo público del pool se alcanza a través de este equipo, y guardar la configuración en disco.

# 7. Haga que internet sepa volver al pool

El tráfico sale con origen `203.0.113.x`. Para que la respuesta vuelva, internet necesita saber que `203.0.113.0/28` se alcanza a través de este equipo. Vea en el diagrama el camino de vuelta:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart RL
    subgraph inet["Internet"]
        X["Sitio"]
        U["Upstream<br/><small>AS 64500</small>"]
    end
    P(["<b>Prisma</b><br/><small>AS 65000</small>"])
    S["Suscriptor<br/><small>100.64.0.5</small>"]
    P -. "anuncia 203.0.113.0/28<br/>en BGP" .-> U
    X -- "respuesta para 203.0.113.5" --> U
    U -- "sabe que el /28<br/>está detrás del Prisma" --> P
    P -- "destraduce a<br/>100.64.0.5" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Hay dos formas:

| Forma | Cuándo usarla |
|-------|---------------|
| El upstream apunta una ruta estática al pool, con próximo salto `198.51.100.2` | Enlace con un solo proveedor, que acepta configurar la ruta |
| El propio equipo anuncia el prefijo en BGP | La forma normal en un ISP con AS propio |

## Anunciar el pool en BGP

Para anunciar desde aquí, el prefijo tiene que existir en la tabla de rutas (la ruta `blackhole` lo logra) y estar declarado en el BGP:

```
configure
 router static
  203.0.113.0/28 next-hop blackhole description pool residencial
  exit
 router bgp 65000
  bgp router-id 198.51.100.2
  neighbor 198.51.100.1 remote-as 64500
  neighbor 198.51.100.1 maximum-prefix 10000
  address-family ipv4 unicast
   network 203.0.113.0/28
  exit-address-family
  exit
 commit
```

De `router bgp` hacia adentro la sintaxis es la del enrutamiento (FRR), y la VTY le entrega esas líneas tal como se escribieron.


:::info
La ruta `blackhole` (una ruta que descarta) no retiene ningún tráfico de suscriptor: el CGNAT trata el paquete antes de la consulta de ruta. Solo le da al BGP algo que anunciar.

:::

## Los avisos del `commit`

**Si olvida el anuncio** y el equipo tiene BGP, el `commit check` avisa. El aviso ya trae las dos líneas que lo resuelven:

```
warning: pool 'dinamico': nothing here announces 203.0.113.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '203.0.113.16/28 next-hop blackhole' under 'router static', and 'network 203.0.113.16/28' under the BGP address family
```

La ruta que sugiere el aviso es una ruta de `router static` como la de arriba, y se escribe allí tal como él la imprime. Este aviso no rechaza el commit, porque anunciar el pool desde otro equipo es un diseño válido.

**Sin el** `**maximum-prefix**`, el `commit` también avisa, y con razón: un vecino que filtre la tabla entera llena la memoria del equipo.

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 198.51.100.1
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 198.51.100.1 remote-as 64500
```

# 8. Guarde

```
prisma# [edit] exit
prisma> save
```

```
configuration saved to /etc/prisma-routing/prisma-routing.conf
```


:::warning
`commit` hace que valga ahora. `save` lo graba en disco. Sin el `save`, todo lo de esta guía desaparece en el próximo arranque.

:::

# Próximo paso

* Modo dinámico (`bpa`): [CGNAT 5: el colector IPFIX](/s/wiki-es/doc/cgnat-5-el-colector-ipfix-LRoFMCdHje)
* Modo determinístico: [CGNAT 6: verificar con un suscriptor](/s/wiki-es/doc/cgnat-6-verificar-con-un-suscriptor-IeAcAhK8Hf)
