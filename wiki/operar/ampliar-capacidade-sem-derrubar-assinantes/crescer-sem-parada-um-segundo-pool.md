# Crescer sem parada: um segundo pool

Esta página mostra como acrescentar capacidade sem derrubar ninguém: em vez de crescer o pool existente, você cria um segundo pool para uma faixa nova de assinantes.


:::info
**Em poucas palavras:** um pool é escolhido pelo **prefixo interno** do assinante. Um pool novo, servindo outra faixa interna, tem o próprio mapeamento e não mexe no existente. Os assinantes novos são provisionados na faixa nova.

:::

# Como funciona

Observe no diagrama que cada faixa interna de assinantes vai para o seu próprio pool, e o pool antigo continua com o mesmo mapeamento.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        A["Assinantes antigos<br/><small>100.64.0.0/22</small>"]
        B["Assinantes novos<br/><small>100.64.4.0/22</small>"]
    end
    subgraph caixa["Prisma"]
        P1(["<b>pool residencial</b><br/><small>intocado</small>"])
        P2(["<b>pool residencial-2</b><br/><small>a capacidade nova</small>"])
    end
    subgraph inet["Internet"]
        O1["Prefixo público atual"]
        O2["Prefixo público novo"]
    end
    A -- "escolhido pelo prefixo interno" --> P1
    B -- "escolhido pelo prefixo interno" --> P2
    P1 -- "mesmo mapeamento de antes" --> O1
    P2 -- "mapeamento próprio" --> O2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P1,P2 prisma
```

A configuração fica assim:

```
nat
 cgnat
  pool residencial      ← intocado, mantém o mapeamento
   prefix-inside 100.64.0.0/22
   prefix-outside 200.150.0.16/28
   exit
  pool residencial-2    ← a capacidade nova
   prefix-inside 100.64.4.0/22
   prefix-outside 45.170.16.0/26
   exit
  exit
 exit
```

# Passo a passo


1. Reserve uma faixa interna nova, que não se sobreponha à do pool existente.
2. Crie o pool novo com essa faixa interna e o prefixo público novo, como no exemplo acima.
3. Provisione os assinantes **novos** na faixa interna do pool novo, conforme eles chegam.

# Regras que acompanham

* Assinantes existentes **não devem** ser movidos entre os pools enquanto em serviço: mover um é o mesmo re-mapeamento, um cliente por vez.
* Os dois pools convivem indefinidamente. **Não há requisito de fundi-los**, e fundir depois é exatamente a parada que isso evitou.
* Cada pool tem o próprio registro de auditoria, então uma resposta sobre um assinante nomeia o pool que o atendeu.
* Em pool dinâmico o mesmo caminho vale, pelo mesmo motivo: o pool novo tem os próprios blocos e o existente não é reconstruído.

O custo é fatiar o espaço de endereços com antecedência e carregar dois pools em vez de um. É o preço de não desconectar todo mundo, e costuma ser barato.

## E as VRFs?

Caixas multi-cliente têm uma terceira opção: amarrar pools a **VRFs** (tabelas de roteamento separadas dentro da mesma caixa), para que uma mesma faixa interna seja servida por dois pools sem sobreposição. Isso resolve a separação entre clientes, não capacidade: dois pools na mesma VRF continuam não podendo reivindicar a mesma faixa.

# Como saber se deu certo

```
show cgnat pool
show cgnat subscriber <ip de cada pool>
show cgnat history
```

Os dois pools aparecem com a definição esperada, e um assinante de cada um devolve o bloco previsto. Um assinante antigo continua com o mesmo bloco de antes.

# Ver também

* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — a visão geral
