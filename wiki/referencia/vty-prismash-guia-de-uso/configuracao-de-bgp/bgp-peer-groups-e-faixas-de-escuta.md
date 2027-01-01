# BGP: peer groups e faixas de escuta

Esta página mostra como configurar muitos vizinhos parecidos de uma vez (peer groups), como tirar um vizinho, e como um hub aceita sessões de qualquer filial de uma faixa sem um `neighbor` para cada uma.


:::info
**Em poucas palavras:** um **peer group** é um molde: você dá o AS e a política ao grupo e os membros herdam. Uma **faixa de escuta** (`bgp listen range`) faz o hub aceitar sessões abertas de qualquer endereço de um prefixo, como membros de um grupo.

:::

# Peer groups

Quarenta peerings não são quarenta estrofes. Declare o grupo, dê o AS a ele, e os membros herdam:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```


1. `neighbor IX peer-group`: cria o grupo `IX`.
2. `neighbor IX remote-as 65100`: o AS vale para todos os membros.
3. As duas últimas linhas põem dois vizinhos no grupo.

Ao completar `neighbor` com TAB, a caixa mostra os vizinhos que existem com o AS do outro lado ao lado, e marca quais nomes são grupos: um grupo não é um roteador, e procurar por ele como se fosse custa tempo.

# Tirar um vizinho

`no neighbor <vizinho>` tira o vizinho inteiro, num commit só: primeiro as sentenças dele em cada família de endereço, por último o `remote-as` e a participação num peer group.

* Um peer group que algum membro ainda cita é recusado, com os membros: o roteamento levaria os membros junto com o grupo.
* Também é recusado um grupo que uma faixa de escuta ainda cita (abaixo), com a faixa.
* O `no` vale no bloco em que é digitado: o mesmo endereço no `router bgp 65000` e no `router bgp 65000 vrf red` são dois vizinhos.

# Aceitar vizinhos de uma faixa

Um hub com uma sessão por filial precisaria de um `neighbor` por filial, digitado no hub a cada filial nova. Uma **faixa de escuta** (*listen range*) inverte isso. Observe no diagrama que quem abre a sessão é a filial, e o hub só aceita:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph fil["Filiais em 10.255.1.0/24"]
        F1["Filial 1<br/><small>10.255.1.2</small>"]
        F2["Filial 2<br/><small>10.255.1.6</small>"]
    end
    H(["<b>Prisma (hub)</b><br/><small>bgp listen range<br/>10.255.1.0/24</small>"])
    G["Peer group SPOKES<br/><small>AS, BFD, timers e política</small>"]
    F1 -- "abre a sessão" --> H
    F2 -- "abre a sessão" --> H
    H -- "cada sessão aceita<br/>vira membro" --> G
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class H prisma
```

A sessão aceita vira membro do peer group: leva o AS, o BFD, os timers e a política do grupo.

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

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `bgp listen range <prefixo> peer-group <grupo>` | Aceita sessões de qualquer endereço do prefixo, como membros do grupo. IPv4 ou IPv6. Pode repetir. | nenhum |
| `bgp listen limit <1-65535>` | O máximo de sessões que todas as faixas juntas podem ter. A seguinte é recusada. | 100    |

* `remote-as external` no grupo aceita o AS que a filial anunciar, desde que não seja o desta caixa.
* O hub nunca abre essas sessões: cada filial configura o hub como um vizinho comum.
* O TAB completa o nome do grupo depois de `peer-group`.

## O que o `commit check` recusa

Antes de tocar no roteamento:

* uma faixa cujo grupo não foi declarado, ou não tem `remote-as`: as sessões tiram o AS dele;
* um prefixo com bits de host, como `10.9.9.1/24`: o roteamento guardaria `10.9.9.0/24`, e a caixa diz para escrever assim;
* duas faixas do mesmo router que se sobrepõem: um endereço pertence a uma faixa só.

# Como saber se deu certo

No `show bgp summary`, uma sessão aceita de uma faixa vem marcada com `*`, e uma última linha conta essas sessões contra o limite (veja [BGP: ler a sessão quando algo está errado](/s/wiki/doc/bgp-ler-a-sessao-quando-algo-esta-errado-IexLNQLP73)).

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a visão geral
* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — um desenho completo com faixas de escuta, BFD, dois hubs e a política que separa o overlay
