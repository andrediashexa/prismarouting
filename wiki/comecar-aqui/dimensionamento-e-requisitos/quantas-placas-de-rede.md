# Quantas placas de rede

Esta página explica quantas placas de rede a caixa precisa e o que muda entre ter uma ou duas. A diferença não é desempenho: é onde fica a gerência.


:::info
**Em poucas palavras:** uma placa já serve. Com duas, e a gerência informada na instalação, reiniciar o dataplane não derruba a sua sessão.

:::

# Uma placa ou duas

O **dataplane** é a parte da caixa que encaminha os pacotes. Ele reivindica todas as placas menos a que foi respondida como rede de gerência na instalação, e nunca a última.

* **Uma placa** é como a maioria das pessoas conhece este produto: uma máquina virtual com uma placa virtual. O dataplane fica com a porta e o endereço de gerência vai junto, para a interface que o dataplane mantém emparelhada com ela do lado do Linux. A caixa deixa de ser alcançada *ao lado* do dataplane e passa a ser alcançada *através* dele, com o mesmo MAC. Nada do outro lado do cabo precisa reaprender.
* **Duas placas** é o formato de uma appliance no rack. Com uma gerência respondida, a gerência fica **ao lado** do dataplane.

Veja no diagrama por onde passa a sua sessão de gerência em cada caso:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G1["Sua sessão<br/>de gerência"]
    G2["Sua sessão<br/>de gerência"]
    subgraph uma["Caixa de uma placa"]
        D1(["<b>Dataplane</b>"])
        L1["Linux<br/><small>interface par</small>"]
    end
    subgraph duas["Caixa de duas placas"]
        D2(["<b>Dataplane</b><br/><small>placa dos assinantes</small>"])
        L2["Linux<br/><small>placa de gerência</small>"]
    end
    G1 -- "passa através<br/>do dataplane" --> D1
    D1 --> L1
    G2 -- "chega direto,<br/>ao lado do dataplane" --> L2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class D1,D2 prisma
```

Com uma placa só, reiniciar o dataplane (ou reiniciar a caixa) derruba a sessão junto. A caixa volta a ser alcançável quando o dataplane sobe, sem ninguém digitar nada no console.

| Placas | O que a caixa faz | O que você paga |
|--------|-------------------|-----------------|
| 1      | Entrega a placa ao dataplane e leva o endereço de gerência para o par | Reiniciar o dataplane derruba a sessão de gerência até ele voltar |
| 2 ou mais, com gerência respondida na instalação | Fica com todas menos a de gerência | Nada            |
| 2 ou mais, com gerência `none` | Fica com todas. O endereço de gerência, se houver, vai para o par da placa que o carregava | O mesmo da caixa de uma placa |

# Placa acrescentada com a caixa ligada

Uma placa posta na máquina com a caixa rodando (numa máquina virtual, uma placa acrescentada pelo hipervisor) encaminha **na hora**, sem reiniciar nada, se a regra do boot a reivindicaria.

* Ela entra com o nome que o Linux deu a ela e se configura na VTY como qualquer outra.
* `show interface` avisa que ela está num modo provisório.
* `system dataplane restart`, na janela que você escolher, passa essa placa para o modo definitivo.


:::warning
`system dataplane restart` custa as sessões de todos os assinantes e alguns segundos sem encaminhar. A tela diz isso antes de agir.

:::

# A placa precisa ser um dispositivo PCI

O dataplane pega a porta pelo endereço PCI dela. Uma interface que **não** tem endereço PCI não pode ser entregue: `lo`, uma bridge, um bond e um veth não têm.

Nesse caso a caixa escreve `no-pci` no arquivo do dataplane, sobe, roteia, responde, e não encaminha nada. O autoteste de boot diz isso, em vez de deixar você descobrir pelo contador parado.

# Ver também

* [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz): como conferir e escolher a placa
* Volte para [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s)
