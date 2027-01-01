# Caixa de uma placa só: a gerência vai junto

Esta página explica como fica a gerência numa caixa que tem uma placa só, como a maioria das máquinas virtuais. Ali não existe segunda placa. A regra resolve sozinha: **a placa vai para o dataplane e o endereço de gerência vai junto com ela**, sem você digitar nada.

# Como funciona

O dataplane fica com a porta e mantém, do lado do Linux, uma interface emparelhada com ela. O endereço de gerência passa a morar nessa interface. A caixa deixa de ser alcançada *ao lado* do dataplane e passa a ser alcançada *através* dele.

Repare no diagrama que o seu acesso de gerência entra pela mesma placa do tráfego e só depois chega ao Linux:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    OP["Você<br/><small>ssh de gerência</small>"]
    subgraph caixa["A caixa"]
        P(["<b>Dataplane</b><br/><small>fica com a única placa</small>"])
        L["Linux<br/><small>interface emparelhada<br/>192.0.2.10/24</small>"]
    end
    OP -- "chega pela placa,<br/>mesmo MAC de antes" --> P
    P -- "entrega a gerência<br/>à interface par" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

A placa mantém o mesmo MAC na travessia. Nada do outro lado do cabo precisa reaprender nada.

# O caminho de volta é calculado no boot

O endereço, o MAC e o gateway são lidos da placa no boot, na janela em que ela ainda é legível. Esse registro não sobrevive ao boot que o calculou. Por isso ele nunca está velho: um registro gravado num `commit` descreveria a caixa do dia em que foi escrito.

A rota default é reposta no Linux junto com o endereço. É ela que mantém a caixa alcançável de fora da própria sub-rede.


:::warning
Se a caixa subir com a placa entregue e **nada** do outro lado tiver ficado com ela, ela avisa no console em vez de subir calada:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

Nesse estado a caixa não tem endereço e só é consertada pelo console.

:::

# Como saber se deu certo

Depois do reinício que entrega a placa ao dataplane, a caixa continua respondendo no mesmo endereço de gerência. `show hardware` diz que o dataplane ficou com a placa porque ela é a única.

# Ver também

* [Escolher a placa do dataplane](/s/wiki/doc/escolher-a-placa-do-dataplane-UwsplEYSI1)
* Volte para [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz)
