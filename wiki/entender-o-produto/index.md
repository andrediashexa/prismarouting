# Entender o produto

Esta seção explica por que o produto é como é. Leia quando precisar decidir a arquitetura da sua rede ou avaliar se o CGNAT por bloco de portas atende ao seu caso.


:::info
**Em poucas palavras:** o Prisma dá a cada assinante um **bloco de portas** inteiro, em vez de registrar cada conexão. Assim o log de CGNAT cai de terabytes para um registro por bloco (modo **BPA**) ou para zero (modo **determinístico**).

:::

# A ideia em uma frase

O **CGNAT** é a tradução que põe muitos assinantes com endereço privado atrás de poucos endereços públicos. O CGNAT convencional registra cada fluxo (cada conexão), e esse log vira o item mais caro do sistema.

O CGNAT por bloco entrega a cada assinante um **bloco contíguo de portas** (uma faixa seguida, por exemplo 1024 a 2047). Com isso o log cai para:

* **um registro por bloco**, no modo **BPA** (*Bulk Port Allocation*), que aloca os blocos sob demanda;
* **zero registros**, no modo **determinístico**, que **calcula** o bloco por uma fórmula em vez de alocar.

BPA é só o modo dinâmico. O determinístico não é um tipo de BPA.

Observe no desenho que dois assinantes saem pelo mesmo endereço público, cada um na sua faixa de portas, e que o coletor recebe um registro por bloco, não por conexão.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        A["Assinante A<br/><small>100.64.0.10</small>"]
        B["Assinante B<br/><small>100.64.0.11</small>"]
    end
    P(["<b>Prisma</b><br/><small>troca o endereço privado<br/>por um público</small>"])
    subgraph inet["Internet"]
        S["Site"]
    end
    C[("Coletor de logs")]
    A -- "endereço privado" --> P
    B -- "endereço privado" --> P
    P -- "203.0.113.5<br/>A: portas 1024–2047<br/>B: portas 2048–3071" --> S
    P -. "BPA: 1 registro por bloco<br/>determinístico: nenhum" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Páginas desta seção

| Página | Responde |
|--------|----------|
| [Prisma Routing — visão geral](/s/wiki/doc/prisma-routing-visao-geral-cNtWoccoy5) | O que é o produto, do que é feito e o que ainda não existe |
| [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) | Determinístico (bloco por fórmula) e BPA (bloco alocado sob demanda): a diferença, a conta e o que cada um exige |
| [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) | O par ativo/standby com VRRP: como montar, o que a troca preserva e o que ela derruba |

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a consequência prática dessa escolha
