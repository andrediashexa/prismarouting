# VM: o que uma medição de vazão mede

Esta página explica por que um número de vazão medido numa VM não diz quanto a caixa encaminha.


:::info
**Em poucas palavras:** numa VM você mede o switch virtual do hipervisor, não a caixa. Use a VM para avaliar funcionalidade. Meça vazão de produção numa placa física.

:::

# O caminho que você está medindo

Veja que, antes de chegar ao dataplane, cada pacote passa pelo switch virtual do hipervisor:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G["Gerador de tráfego"]
    subgraph host["Hipervisor"]
        S["Switch virtual<br/><small>limite de pacotes<br/>por segundo</small>"]
        subgraph vm["A VM"]
            P(["<b>Prisma</b><br/><small>placa virtual</small>"])
        end
    end
    G -- "pacotes" --> S
    S -- "entrega só o que<br/>consegue por segundo" --> P
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

O custo do dataplane é por pacote. Numa VM, o que acaba primeiro é a quantidade de pacotes por segundo que o hipervisor entrega à placa virtual.

| O que se mede | O que isso diz |
|---------------|----------------|
| Pacotes por segundo | O limite real do caminho: é ele que acaba primeiro |
| Bits por segundo com quadros pequenos | Pouco: o mesmo limite de pacotes, com poucos bits em cada |
| Bits por segundo com quadros grandes | Mais bits no mesmo número de pacotes. Por isso uma medição com quadros grandes parece melhor, sem que a caixa tenha mudado |

A caixa numa VM serve para avaliar funcionalidade, configuração e comportamento do CGNAT. Vazão de produção se mede numa placa física que o dataplane acesse diretamente.

# Ver também

* [VM: placas de rede virtuais](/s/wiki/doc/vm-placas-de-rede-virtuais-2YlKcsEaVa): a placa física passada para a VM
* Volte para [Rodar o Prisma Routing numa máquina virtual](/s/wiki/doc/rodar-o-prisma-routing-numa-maquina-virtual-4l9Vu3QoL5)
