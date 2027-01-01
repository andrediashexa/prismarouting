# Logging IPFIX e trilha de auditoria

Esta página explica como a caixa permite responder *"quem estava usando este IP público, nesta porta, neste instante?"*. São duas ferramentas diferentes, uma para cada modo de pool.


:::info
**Em poucas palavras:** num pool **determinístico**, a fórmula mais a configuração em vigor respondem, e a **trilha de configuração** prova qual configuração valia. Num pool **BPA**, respondem os registros de conexão (**IPFIX** ou syslog) que a caixa exporta para o **seu coletor**. A caixa não guarda o ano de registros: quem guarda é o coletor.

:::

# Quem responde, em cada modo

| Modo do pool | Quem responde a pergunta | Por quê |
|--------------|--------------------------|---------|
| `deterministic` | a aritmética, mais `show cgnat history` provando qual configuração estava em vigor | não existem eventos de alocação por assinante: a fórmula é sempre a mesma |
| `bpa`        | os registros IPFIX ou syslog guardados no coletor | o bloco é entregue quando o assinante aparece, então só o registro diz de quem era |

**IPFIX** é um formato padrão para exportar registros de rede para um **coletor**, o servidor que recebe e guarda esses registros.

O diagrama mostra o que fica em cada lugar. Observe que o histórico de um ano fica no coletor, e a caixa guarda só a trilha e o que ainda não conseguiu entregar.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Na caixa (volume de log)"]
        P(["<b>Prisma</b>"])
        T["Trilha de configuração<br/><small>qual definição valia, e quem mudou</small>"]
        S["Transbordo<br/><small>o que o coletor ainda não recebeu</small>"]
    end
    C[("Seu coletor<br/><small>guarda o ano de registros</small>")]
    P -- "anota cada mudança" --> T
    P -- "pool BPA: um registro por bloco<br/>(IPFIX ou syslog)" --> C
    P -. "coletor fora do ar" .-> S
    S -. "entrega quando ele volta" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```


:::info
**A caixa não guarda os registros de conexão: ela os exporta, e quem guarda o ano de guarda é o seu coletor.** O volume de log da caixa tem só duas coisas: a trilha de configuração e o **transbordo** do exportador (os registros que um coletor fora do ar ainda não recebeu). O transbordo de cada transporte para num teto tirado do tamanho desse volume: nos 30 GB padrão, cerca de 267 dias de IPFIX sobre TCP a 200 mil assinantes. Quando o transbordo não está num volume próprio, o teto é 256 MB. É esse teto que diz quanto tempo a caixa aguenta exportando para um coletor inalcançável, e nada ali é histórico.

:::

# Modo determinístico: a configuração é o log

Não existem eventos de alocação por assinante, então não há o que exportar. A prova oferecida a uma autoridade é:

> o algoritmo, mais a configuração que estava em vigor naquele instante

Isso só se sustenta enquanto se souber **qual** configuração estava em vigor. É para isso que existe a [trilha de configuração](/s/wiki/doc/a-trilha-de-configuracao-quem-mudou-o-que-vUhsrZDfL6).


:::warning
**Uma exceção: a** `**reserve**`**.** Um pool determinístico com `reserve` guarda blocos fora da fórmula para entregar a quem enche o próprio bloco. Esses são justamente os blocos que a fórmula **não** produz. Cada um sai como `natEvent 16` ao ser entregue e `natEvent 17` ao voltar, igual a um bloco de um pool BPA. Um pool assim precisa de exportação ligada, como um pool BPA.

:::

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [A trilha de configuração: quem mudou o quê](/s/wiki/doc/a-trilha-de-configuracao-quem-mudou-o-que-vUhsrZDfL6) | o que a trilha guarda, como ela nomeia o operador e `show cgnat history` |
| [Modo BPA: IPFIX por bloco, o nome do assinante e o syslog](/s/wiki/doc/modo-bpa-ipfix-por-bloco-o-nome-do-assinante-e-o-syslog-EVeuP6FJ4p) | o IPFIX por bloco, o assinante no registro e o syslog |
| [O formato do registro, as falhas e a verificação da trilha](/s/wiki/doc/o-formato-do-registro-as-falhas-e-a-verificacao-da-trilha-srAsqjO9hm) | o formato RFC 8158, as falhas e a verificação |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — como ler `show cgnat translation` e o que ele prova
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — o roteiro para atender uma ordem judicial
* [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) — o bloco preso por um forward, e por que ele é uma alocação
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que o volume de log guarda, e o que uma reinstalação apaga
* [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) — o log de eventos da própria caixa (commits, enlaces, logins) é outro fluxo
