# SD-WAN: desvio de tráfego por prefixo e DSCP

Esta página mostra como mandar por um túnel escolhido o tráfego de uma LAN que vai para um prefixo, que leva uma marca DSCP, ou as duas coisas: a voz por um link, um site por outro. O resto segue onde a tabela de roteamento manda. É para quem já tem túneis entre os sites.


:::info
**Em poucas palavras:** o bloco `traffic-steering` passa por cima da tabela de roteamento só para o tráfego que uma regra pega. Quando o túnel da regra não pode levá-lo (caiu, foi rebaixado pela qualidade medida ou a sessão BFD dele caiu), o tráfego volta sozinho para onde a tabela de roteamento manda.

:::

**DSCP** é uma marca no cabeçalho IP que diz que tipo de tráfego é aquele; a voz costuma vir marcada como `ef`. **BFD** é um protocolo que descobre em fração de segundo que o outro lado parou de responder.

# Como funciona

O desenho mostra a filial do exemplo abaixo: o tráfego que chega pela LAN passa pelas regras, e cada regra escolhe um túnel. O que nenhuma regra pega segue a tabela de roteamento.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph lan["LAN (interface ens20)"]
        U["Usuários da filial"]
    end
    P(["<b>Prisma</b><br/><small>traffic-steering<br/>confere cada regra</small>"])
    subgraph saidas["Por onde o pacote sai"]
        T0["tun0<br/><small>túnel para a matriz</small>"]
        T1["tun1<br/><small>túnel para a filial B</small>"]
        RT["Tabela de roteamento<br/><small>o caminho normal</small>"]
    end
    U -- "pacotes chegam" --> P
    P -- "voz (EF) para 198.51.100.128/25<br/>regra VOZ-MATRIZ" --> T0
    P -- "voz (EF) para outro destino: VOZ<br/>203.0.113.0/24: FILIAL-B" --> T1
    P -- "o resto, ou quando<br/>o túnel não pode levar" --> RT
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Exemplo comentado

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

* `interface ens20`: as regras valem para o tráfego que chega pela LAN `ens20`.
* `FILIAL-B`: tudo para 203.0.113.0/24, com qualquer DSCP, sai pelo `tun1`.
* `VOZ`: todo pacote EF sai pelo `tun1`.
* `VOZ-MATRIZ`: pacote EF para 198.51.100.128/25 sai pelo `tun0`.

# As sentenças

| Sentença | Onde | O que faz |
|----------|------|-----------|
| `traffic-steering` | modo de configuração | o nível; `no traffic-steering` tira o bloco inteiro |
| `interface <interface>` | dentro dele | uma LAN em que as regras valem, para o tráfego que chega por ela; pode repetir |
| `rule <nome>` | dentro dele | uma regra, criada ao entrar nela: 1 a 32 letras, dígitos, `.`, `_` ou `-` |
| `match destination <prefixo>` | dentro da regra | o prefixo de destino que ela pega, IPv4 ou IPv6; sem ela, qualquer destino |
| `match dscp <valor>` | dentro da regra | a marca DSCP que ela pega: 0 a 63, `ef`, `af11` a `af43`, `cs0` a `cs7` ou `default`; os dois bits de ECN não são lidos; sem ela, qualquer DSCP |
| `via tun<n>` | dentro da regra | o túnel por onde o tráfego dela sai |

Cada sentença sai com `no` na frente: `no interface <interface>`, `no rule <nome>`, e dentro da regra `no match destination`, `no match dscp`, `no via`.

# Como a caixa decide

* **O prefixo mais específico decide entre as regras**, como em todo roteador. No exemplo, um pacote EF para 198.51.100.200 sai pelo tun0 (o /25 de VOZ-MATRIZ), qualquer outro EF pelo tun1 (VOZ), e qualquer coisa para 203.0.113.0/24 pelo tun1, com qualquer DSCP (FILIAL-B).
* **O tráfego da própria caixa fica onde está.** Um pacote para um endereço da caixa, ou para uma sub-rede em que ela está ligada, nunca é desviado, mesmo com uma regra para qualquer destino.
* **IPv4 e IPv6.** Uma regra com destino desvia a família do destino; uma regra só com DSCP desvia cada família em que o túnel tem endereço.

# O que o `commit check` recusa

Antes de mexer no dataplane, o `commit check` recusa:

* uma regra que não pega nada (sem destino e sem DSCP), ou sem túnel;
* um túnel que a configuração não tem, ou sem endereço da família da regra;
* duas regras com o mesmo match (`dscp ef` e `dscp 46` são o mesmo);
* uma regra para um destino dentro de uma sub-rede ligada à caixa;
* uma interface que é túnel, loopback ou subinterface de VLAN, ou que tem CGNAT;
* interfaces em VRFs diferentes, ou o túnel de uma regra numa VRF diferente da delas;
* uma VRF numerada de 2147483000 a 2147483646: são as tabelas que o desvio usa.

# Próximo passo

[Desvio de tráfego: quando o túnel falha e como acompanhar](/s/wiki/doc/desvio-de-trafego-quando-o-tunel-falha-e-como-acompanhar-s7zDmRfnkH)

# Ver também

* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi): o rebaixamento que tira uma regra do túnel
* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2): os túneis entre os sites
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): os túneis
