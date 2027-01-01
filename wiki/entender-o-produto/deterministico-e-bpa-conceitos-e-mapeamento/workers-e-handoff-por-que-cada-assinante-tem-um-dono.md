# Workers e handoff: por que cada assinante tem um dono

Esta página explica como a caixa divide o trabalho entre os núcleos de CPU sem que eles disputem a mesma memória, e o efeito disso no dimensionamento de um pool BPA.


:::info
**Em poucas palavras:** cada assinante tem um **worker dono**, calculado do próprio pacote. Os pacotes dele, nas duas direções, são levados a esse worker antes de traduzir. No BPA, isso faz a sobreassinatura ser medida **por worker**: dimensione pelo piso que o `show cgnat pool` mostra.

:::

# O problema

Um **worker** é um núcleo de CPU dedicado a processar pacotes. O estado de sessão e o mapa de portas de cada assinante ficam **num worker só, sem lock** (sem trava de acesso compartilhado, o que deixa tudo mais rápido).

Isso só é seguro se **as duas direções de um assinante chegarem ao mesmo worker**. O **RSS** da placa (a função que espalha os pacotes entre os núcleos) não dá essa garantia: na saída ele faz hash no endereço privado, na entrada no público.

# A solução: o handoff

A caixa encaminha o pacote ao worker dono do assinante **antes** de traduzir. Isso é o **handoff** (a passagem do pacote de um worker para outro), e é verificado sobre pacotes reais, não sobre contadores.

O dono é calculado **do próprio pacote, por aritmética**. Na volta, ele sai do endereço público e da porta. É isso que dispensa uma tabela compartilhada entre workers.

Observe no desenho que a ida e a volta chegam a workers diferentes, mas as duas terminam no mesmo dono.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    A["Assinante<br/><small>100.64.0.5</small>"]
    S["Site na Internet"]
    subgraph caixa["Prisma"]
        W1["Worker 1<br/><small>recebeu a ida</small>"]
        W2["Worker 2<br/><small>recebeu a volta</small>"]
        W3(["<b>Worker 3</b><br/><small>dono do assinante:<br/>traduz</small>"])
    end
    A -- "ida: hash no endereço privado" --> W1
    S -- "volta: hash no endereço público" --> W2
    W1 -- "handoff: dono pelo endereço privado" --> W3
    W2 -- "handoff: dono pelo público e a porta" --> W3
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W3 prisma
```

## Separar quem recebe de quem traduz

Com `cgnat-workers <n>`, em `system` > `cpu`, só os últimos `n` workers são donos de assinantes e traduzem. Os outros apenas recebem pacotes da placa e os entregam ao dono. Sem esse ajuste, todo worker faz as duas coisas. A página [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) diz como escolher.

# Em BPA, o pool é fatiado por worker

Alocar blocos seria estado compartilhado entre workers. Para evitar isso, os blocos de um pool dinâmico são **divididos entre os workers**, e cada worker só entrega a um assinante blocos da sua própria fatia.

O worker de um assinante é fixado pelo endereço dele, não por um contador. Então nada equilibra as fatias.


:::warning
**No BPA, a sobreassinatura é medida por worker, não no pool inteiro.** Uma fatia pode esgotar enquanto outra ainda tem blocos livres, e um assinante pode ser recusado com blocos sobrando ao lado.

:::

Por isso o `show cgnat pool` mostra, abaixo da capacidade, o número que o pool **garante** para qualquer conjunto de assinantes, quando esse número é menor que a capacidade. **É contra esse piso que se dimensiona um pool BPA.**

| Situação | Perda em relação à capacidade |
|----------|-------------------------------|
| Endereços internos entregues em sequência a partir do início da faixa (um pool DHCP enchendo de baixo para cima) | Nula                          |
| Pools pequenos com muitos workers | Grande                        |

No determinístico não há fatia a perder: o bloco é a conta, e o piso é igual à capacidade.

## Empréstimo entre workers (`rebalance`)

Existe um mecanismo que empresta um bloco livre de um worker para outro. Ele roda no ciclo de um segundo em que a caixa já expira blocos ociosos. Ele funciona, mas **vem desligado**. `rebalance enable`, em `nat` > `cgnat`, liga.

* Medido com assinantes que repetem a tentativa por conta própria, ele quase elimina as recusas da fatia que esgotou, ao custo de algumas recusas iniciais nos workers que emprestam.
* Com carga uniforme ele não ajuda e pode piorar um pouco. Por isso vem desligado.

Dimensione pelo piso.

# Próximo passo

* [Bypass e o que reconstrói um pool](/s/wiki/doc/bypass-e-o-que-reconstroi-um-pool-WpVTA5qEOA)
