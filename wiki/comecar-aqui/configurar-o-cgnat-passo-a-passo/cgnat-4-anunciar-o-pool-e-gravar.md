# CGNAT 4: anunciar o pool e gravar

Quarto passo do roteiro de CGNAT: fazer a internet saber que o prefixo público do pool é alcançado por esta caixa, e gravar a configuração em disco.

# 7. Faça a internet saber voltar para o pool

O tráfego sai com origem `203.0.113.x`. Para a resposta voltar, a internet precisa saber que `203.0.113.0/28` é alcançado por esta caixa. Veja no diagrama o caminho da volta:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart RL
    subgraph inet["Internet"]
        X["Site"]
        U["Upstream<br/><small>AS 64500</small>"]
    end
    P(["<b>Prisma</b><br/><small>AS 65000</small>"])
    S["Assinante<br/><small>100.64.0.5</small>"]
    P -. "anuncia 203.0.113.0/28<br/>em BGP" .-> U
    X -- "resposta para 203.0.113.5" --> U
    U -- "sabe que o /28<br/>fica atrás do Prisma" --> P
    P -- "destraduz para<br/>100.64.0.5" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Há dois jeitos:

| Jeito | Quando usar |
|-------|-------------|
| O upstream aponta uma rota estática para o pool, com próximo salto `198.51.100.2` | Enlace com um provedor só, que aceita configurar a rota |
| A própria caixa anuncia o prefixo em BGP | O jeito normal num ISP com AS próprio |

## Anunciar o pool em BGP

Para anunciar daqui, o prefixo precisa existir na tabela de rotas (a rota `blackhole` faz isso) e ser declarado no BGP:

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

Do `router bgp` para dentro a sintaxe é a do roteamento (FRR), e a VTY entrega essas linhas a ele como foram digitadas.


:::info
A rota `blackhole` (uma rota que descarta) não prende tráfego nenhum de assinante: o CGNAT trata o pacote antes da consulta de rota. Ela só dá ao BGP algo para anunciar.

:::

## Os avisos do `commit`

**Se você esquecer o anúncio** e a caixa tiver BGP, o `commit check` avisa. O aviso já traz as duas linhas que resolvem:

```
warning: pool 'dinamico': nothing here announces 203.0.113.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '203.0.113.16/28 next-hop blackhole' under 'router static', and 'network 203.0.113.16/28' under the BGP address family
```

A rota que o aviso sugere é uma rota de `router static` como a de cima, e é digitada ali como ele a imprime. Esse aviso não recusa o commit, porque anunciar o pool por outro equipamento é um desenho válido.

**Sem o** `**maximum-prefix**`, o `commit` também avisa, e com razão: um vizinho que vaze a tabela inteira enche a memória da caixa.

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 198.51.100.1
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 198.51.100.1 remote-as 64500
```

# 8. Grave

```
prisma# [edit] exit
prisma> save
```

```
configuration saved to /etc/prisma-routing/prisma-routing.conf
```


:::warning
`commit` faz valer agora. `save` grava em disco. Sem o `save`, tudo deste roteiro some no próximo boot.

:::

# Próximo passo

* Modo dinâmico (`bpa`): [CGNAT 5: o coletor IPFIX](/s/wiki/doc/cgnat-5-o-coletor-ipfix-YL4fQsNv6U)
* Modo determinístico: [CGNAT 6: conferir com um assinante](/s/wiki/doc/cgnat-6-conferir-com-um-assinante-TCce3EqkdN)
