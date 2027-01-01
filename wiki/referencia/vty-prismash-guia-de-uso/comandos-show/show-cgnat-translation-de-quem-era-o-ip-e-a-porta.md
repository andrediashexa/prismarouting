# show cgnat translation: de quem era o IP e a porta

Esta página mostra como descobrir qual assinante estava atrás de um IP público e porta, agora ou num instante passado. É o comando que responde uma ordem judicial, e a resposta dele diz quanto vale como prova.


:::info
**Em poucas palavras:** `show cgnat translation <ip> <porta>` dá o assinante. `FORMULA` na resposta quer dizer pool determinístico, e vale para o passado. `BPA` ou `DETERMINISTIC RESERVE` com `NOW ONLY` descreve só o agora: o passado está no log de blocos que foi ao coletor.

:::

# Exemplo

```
show cgnat translation <endereço-público> <porta> [at <tempo>]
```

* Sem `at`, a resposta é para agora.
* Com `at`, a resposta é para um instante passado, escrito como o `since` do `show log`: `2026-10-05T14:00`, ou `2h` para trás de agora.
* Numa caixa com PPPoE, a resposta traz embaixo a sessão PPPoE que tinha aquele endereço interno, agora ou no instante pedido.

# Como ler a resposta

No diagrama, observe que a palavra na resposta decide onde está a prova do passado.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    T(["<b>show cgnat translation</b><br/><small>IP público + porta</small>"])
    Q{"O que a resposta traz?"}
    A["<b>FORMULA</b> · past or present<br/><small>pool determinístico: a conta é estável<br/>e vale para um instante passado</small>"]
    B["<b>BPA</b> ou <b>DETERMINISTIC RESERVE</b> · NOW ONLY<br/><small>alocação sob demanda:<br/>descreve só o agora</small>"]
    H["show cgnat history<br/><small>qual configuração valia na data</small>"]
    C[("Coletor IPFIX<br/><small>registros de bloco</small>")]
    T --> Q
    Q -- "pool determinístico" --> A
    Q -- "bloco BPA ou da reserva" --> B
    A -- "confirme com" --> H
    B -- "o passado está em" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T prisma
    class C ext
```

| A resposta traz | O que quer dizer |
|-----------------|------------------|
| `FORMULA`, `past or present` | Pool **determinístico**: o assinante é calculado por uma conta fixa sobre a configuração. A conta é estável, então vale para um instante passado, junto com `show cgnat history` |
| `BPA` ou `DETERMINISTIC RESERVE`, `NOW ONLY` | Bloco **BPA** (alocado sob demanda) ou da reserva. Descreve o **agora**. O passado está nos registros IPFIX que foram ao coletor |

Uma resposta de bloco BPA ou da reserva **nunca** afirma `FORMULA`. Essa recusa é deliberada: tratar uma alocação sob demanda como se fosse aritmética estável seria apresentar como prova algo que não sustenta a afirmação.

## Quando o `at` é recusado

O `at` só vale onde a resposta é a fórmula: um pool determinístico, fora da reserva. A fórmula vale para qualquer instante.

Para um bloco BPA ou da reserva, a caixa recusa o `at` e diz onde está o passado:

* o log de blocos dá o endereço interno;
* `show pppoe history address <a> at <tempo>` dá a sessão.

# A trilha de configuração: `show cgnat history`

No modo determinístico, `show cgnat history` é o outro lado da resposta: qual configuração estava em vigor naquela data, e quem a colocou lá.

`show cgnat history verify` prova que essa trilha não foi alterada depois. Ele confere o encadeamento de hashes e nomeia a primeira entrada que não bate.


:::warning
Rode `show cgnat history verify` antes de entregar uma resposta a uma ordem judicial, e antes de apagar o disco de uma caixa.

:::

# Ver também

* [show cgnat: as perguntas do CGNAT](/s/wiki/doc/show-cgnat-as-perguntas-do-cgnat-k91qbh2XA2) — os outros `show cgnat`
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o que responde pelo passado
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
