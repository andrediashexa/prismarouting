# Determinístico e BPA — conceitos e mapeamento

Esta página explica como o bloco de portas de um assinante é decidido em cada um dos dois modos de pool, e o que isso muda na prática. Leia antes de escolher o modo de um pool ou de mexer em qualquer campo de mapeamento.


:::info
**Em poucas palavras:** os dois modos dão a cada assinante um **bloco contíguo de portas**. No **determinístico**, o bloco sai de uma **fórmula** e não há log de alocação. No **BPA**, o bloco é **alocado sob demanda** e cada alocação vira um registro exportado.

:::

# Duas formas de CGNAT por bloco

Os dois modos trocam o registro por fluxo por um **bloco contíguo de portas** por assinante. O que muda é **como** o bloco é atribuído e, com isso, o que precisa ser registrado.

* **Determinístico** (`mode deterministic`): o bloco sai de uma **fórmula** sobre a configuração do pool. Para achar quem usava um IP e uma porta, basta fazer a conta. Não há log nenhum de alocação.
* **BPA** (`mode bpa`, *Bulk Port Allocation*): os blocos são **alocados dinamicamente**. O assinante recebe uma primeira alocação e ganha mais blocos em degraus, conforme enche os que tem. Cada alocação e cada liberação vira um registro, e são esses registros que respondem quem usava a porta.

No BPA, três campos controlam os degraus:

| Campo | O que faz |
|-------|-----------|
| `block-size` | O tamanho de cada degrau |
| `max-blocks` | O teto de blocos por assinante |
| `initial-allocation` | Uma primeira alocação maior que o degrau, se você quiser |

Observe no desenho a diferença essencial: no determinístico a conta substitui o log; no BPA o registro exportado é a única ligação entre o bloco e o assinante.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph det["Determinístico"]
        A1["Assinante<br/><small>100.64.0.5</small>"]
        F(["<b>Prisma</b><br/><small>calcula pela fórmula</small>"])
        B1["Endereço público<br/>+ bloco de portas"]
        A1 -- "pacote chega" --> F
        F -- "sempre o mesmo resultado" --> B1
    end
    subgraph bpa["BPA"]
        A2["Assinante<br/><small>100.64.0.6</small>"]
        L(["<b>Prisma</b><br/><small>tira da lista de blocos livres</small>"])
        B2["Endereço público<br/>+ bloco de portas"]
        C[("Coletor")]
        A2 -- "pacote chega" --> L
        L -- "entrega um bloco" --> B2
        L -. "1 registro por alocação<br/>e por liberação" .-> C
    end
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,L prisma
    class C ext
```

BPA é **só** o modo dinâmico. O determinístico não é um tipo de BPA: o guarda-chuva dos dois é *CGNAT por bloco de portas*, e a escolha é entre determinístico e BPA.


:::info
O módulo do dataplane que faz as duas coisas se chama `bpa`, e esse nome aparece em contadores e identificadores internos **para os dois modos**. Continua assim para não quebrar scripts e caixas instaladas, mas não quer dizer que um pool determinístico seja BPA. Na VTY, os comandos são `show cgnat ...`, e `show nat64 ...` para olhar só os pools NAT64.

:::

# Comparação lado a lado

|     | Determinístico (`mode deterministic`) | BPA (`mode bpa`) |
|-----|-------------------------------------|----------------|
| Como o bloco é atribuído | Por fórmula                         | Sob demanda    |
| Log de alocação | **Nenhum**, exceto os blocos da `reserve`, registrados um a um | Um registro IPFIX por bloco alocado e por bloco liberado |
| Endereços públicos necessários | Todos os assinantes precisam caber  | Sobreassinatura possível |
| Prova para autoridade | Algoritmo + configuração vigente (trilha), mais os registros dos blocos da reserva | Os registros IPFIX |
| Bloco extra para quem enche o seu | Só com `reserve` configurada        | Sim, até `max-blocks` |

**Sobreassinatura** quer dizer ter mais assinantes do que caberiam se todos usassem o bloco ao mesmo tempo. Exemplo: 200 mil assinantes em determinístico com blocos de 512 portas exigem um `/21` público. Em BPA com sobreassinatura, bem menos.


:::warning
**Um pool BPA sem exportação é um pool que ninguém consegue responder.** Em BPA, o registro exportado é a única prova de quem estava atrás de uma porta pública. O `commit` não recusa nem avisa sobre um pool sem coletor, porque um pool montado antes do coletor existir é uma configuração correta. A conferência é sua:

* `show cgnat logging` diz se a exportação está ligada e para onde vai;
* o autoteste de boot acusa uma exportação que a configuração salva liga e o dataplane não tem.

Vale o mesmo para um pool determinístico com `reserve`.

:::

# Para aprofundar

| Página | Responde |
|--------|----------|
| [Mapeamento determinístico: como a fórmula decide o bloco](/s/wiki/doc/mapeamento-deterministico-como-a-formula-decide-o-bloco-oDmBkPd8EP) | A conta, as regras que ela impõe, `interleaved` x `blocked`, a `reserve` e por que mudar o pool move todo mundo |
| [Workers e handoff: por que cada assinante tem um dono](/s/wiki/doc/workers-e-handoff-por-que-cada-assinante-tem-um-dono-ECS4BtnKVe) | Como o tráfego é dividido entre núcleos, e por que no BPA a sobreassinatura é medida por worker |
| [Bypass e o que reconstrói um pool](/s/wiki/doc/bypass-e-o-que-reconstroi-um-pool-WpVTA5qEOA) | Tráfego que sai sem tradução, e quais mudanças derrubam o pool ou são aplicadas com tráfego |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — onde a teoria vira campo configurável
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a consequência legal do modo escolhido
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — `max-blocks`, `reserve` e o que o operador vê
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — por que a fórmula dispensa sincronismo, e por que BPA não tem essa garantia
