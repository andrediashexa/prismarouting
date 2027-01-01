# GRE e IPIP: tabelas, MTU e MSS

Esta página explica as duas tabelas de roteamento que um túnel usa e como ajustar o tamanho dos pacotes para eles não saírem quebrados.


:::info
**Em poucas palavras:** a tabela de baixo (underlay) leva os pacotes de fora até a outra caixa; a de cima (overlay) guarda o endereço do túnel e o que passa por dentro. Num GRE sobre IPv4, use `mtu 1476`; num IPIP, `mtu 1480`.

:::

# A tabela de baixo e a de cima

O desenho mostra o exemplo da página principal: o túnel vive na tabela principal, e a WAN na tabela 10. O pacote que entra no túnel ganha o cabeçalho GRE e é roteado na tabela de baixo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Esta caixa"]
        subgraph cima["Tabela de cima: overlay (principal)"]
            T["tun0<br/><small>10.255.0.1/30<br/>rotas aprendidas por dentro</small>"]
        end
        subgraph baixo["Tabela de baixo: underlay (vrf 10)"]
            W["enp1s0, a WAN<br/><small>192.0.2.1/30</small>"]
        end
    end
    R["Outra caixa<br/><small>192.0.2.2</small>"]
    T -- "o pacote ganha o cabeçalho GRE<br/>e é roteado na tabela 10" --> W
    W -- "sai de 192.0.2.1<br/>para 192.0.2.2" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T,W prisma
```

| Tabela | Onde se diz | Para quê |
|--------|-------------|----------|
| a de baixo (*underlay*) | `tunnel underlay vrf <id>` no túnel, e `vrf <id>` na WAN | onde ficam os endereços das pontas e a rota até a outra caixa |
| a de cima (*overlay*) | `vrf <id>` no túnel, ou nada para a principal | onde ficam o endereço do túnel e as rotas aprendidas por dentro dele |

**Por que separar:** isso impede que uma rota padrão aprendida pelo túnel vire a rota até a ponta do próprio túnel.

A origem do túnel tem que ser um endereço de uma interface na tabela de baixo. Se não for, o `commit check` avisa:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

# MTU e MSS

**MTU** é o tamanho máximo de pacote que passa sem ser quebrado (fragmentado). **MSS** é o tamanho máximo de dados que o TCP combina no começo de cada conexão.

Todo pacote que entra no túnel ganha um cabeçalho:

| Tipo | Por cima de IPv4 | Por cima de IPv6 |
|------|------------------|------------------|
| GRE  | 24 bytes         | 44 bytes         |
| IPIP | 20 bytes         | 40 bytes         |

| Ajuste | O que faz |
|--------|-----------|
| sem `mtu` | o túnel fica em 1500, como qualquer interface; numa WAN de 1500 os pacotes cheios saem então fragmentados |
| `mtu 1476` num GRE (ou `mtu 1480` num IPIP) | faz os pacotes cheios caberem |
| `tcp-mss <n>` | abaixa o MSS que o TCP pede nas duas direções; o IPv6 fica 20 abaixo. Vale em qualquer interface, não só num túnel |

Medido em laboratório: um SYN que saiu com MSS 1360 chegou do outro lado com 1300, sob `tcp-mss 1300`.

# Próximo passo

[GRE e IPIP: roteamento, CGNAT, telas e recusas](/s/wiki/doc/gre-e-ipip-roteamento-cgnat-telas-e-recusas-bEYaqtEBVC)
