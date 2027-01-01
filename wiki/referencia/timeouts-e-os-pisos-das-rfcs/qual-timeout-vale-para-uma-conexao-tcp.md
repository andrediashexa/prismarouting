# Qual timeout vale para uma conexão TCP

Esta página explica como uma sessão TCP muda de timeout ao longo da vida dela. É isso que decide quanto tempo uma porta fica fora de circulação depois que a conexão acabou.


:::info
**Em poucas palavras:** uma conexão encerrada com **reset** devolve a porta quase na hora; uma encerrada com o fechamento normal espera o transitório (240 s), não as duas horas. Só fica no `tcp-established` a conexão que **ninguém fechou**.

:::

# Os estados

Os quatro pisos não se aplicam todos ao mesmo tempo. Uma sessão TCP muda de timeout conforme o que passa por ela.

Observe no desenho que só o caminho "ninguém fechou" segura a porta pelo tempo longo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["SYN enviado<br/><small>tcp-syn, 20 s</small>"]
    E["Estabelecida<br/><small>tcp-established</small>"]
    T["Fechando<br/><small>tcp-transitory</small>"]
    L(["<b>Porta liberada</b>"])
    S -- "handshake completa" --> E
    S -- "nunca estabeleceu: expira" --> L
    E -- "FIN de qualquer lado" --> T
    T -- "expira" --> L
    E -- "RST de qualquer lado" --> L
    E -. "ninguém fechou: espera<br/>o tcp-established inteiro" .-> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class L prisma
```

| Estado da conexão | Timeout que vale | Por quê |
|-------------------|------------------|---------|
| SYN enviado, nunca estabeleceu | `tcp-syn` (20 s por padrão) | Um host varrendo a internet produz um destes por sondagem; presos pelo transitório, esgotariam o bloco do próprio assinante |
| Estabelecida      | `tcp-established` | A conexão está viva, ainda que ociosa |
| FIN visto, de qualquer um dos lados | `tcp-transitory` | Alguém começou a fechar: ela sai do timeout longo na hora |
| RST visto, de qualquer um dos lados | Nenhum: a porta é liberada | Um reset acabou com a conexão; não há o que segurar |

O rastreamento vale **nos dois sentidos**: o reset ou o fechamento contam venha de onde vier, porque quem encerra uma conexão tanto pode ser o assinante quanto o outro lado.

# O que isso diz sobre um bloco cheio


:::info
Isso importa quando um assinante enche o bloco sem tráfego que justifique. Se as portas estivessem presas por conexões já encerradas, o número cairia sozinho em poucos minutos. Um bloco que não esvazia é bloco cheio de sessões que ninguém fechou (aplicação que abandona socket, ou host infectado), e não de sobras do que já terminou.

:::

# Próximo passo

* [Configurar timeouts e a retenção de bloco](/s/wiki/doc/configurar-timeouts-e-a-retencao-de-bloco-dHtD96oEfd)
