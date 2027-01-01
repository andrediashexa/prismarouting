# Hairpinning: um assinante alcançando outro

Esta página explica o **hairpinning**: dois assinantes atrás do mesmo CGNAT se alcançando pelo endereço público. É o sintoma que quase ninguém atribui ao CGNAT.


:::info
**Em poucas palavras:** o pacote de A para o endereço público de B entra no Prisma, dá meia-volta (como um grampo de cabelo, *hairpin*) e chega a B. B enxerga A pelo endereço **público** de A. O Prisma faz isso sozinho, sem configuração.

:::

# Como o pacote faz a volta

Observe no diagrama que o pacote nunca sai para a internet: o Prisma percebe que o destino é um endereço dele e entrega a B.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Assinante A (100.64.0.5)
    participant N as Prisma
    participant B as Assinante B (100.64.0.6)
    A->>N: Para o endereço público de B (203.0.113.18:1536)
    Note over N: Troca a origem de A pelo público dele (203.0.113.17:1536)
    Note over N: O destino é meu: procuro o mapeamento de B
    N->>B: De 203.0.113.17:1536 para 100.64.0.6:5060
    Note over B: A aparece como externo, como a REQ-9 exige
```

B enxerga A pelo endereço **público** de A, como a RFC exige. Mostrar o endereço privado vazaria a topologia interna e quebraria a resposta, porque B responderia para um endereço que não sabe rotear.

# O sintoma quando falta hairpinning

Sem hairpinning, o pacote sai traduzido corretamente e é roteado para um endereço que a própria caixa possui, sem nada que o mande de volta. O sintoma é específico e difícil de atribuir:

* uma câmera que responde da rua, mas não do vizinho;
* um serviço hospedado em casa que funciona para todo mundo **menos** para quem é do mesmo provedor;
* um jogo que hospeda partida para todos, menos para os jogadores do mesmo provedor.

# Pacote sem sessão

Um pacote endereçado a um dos nossos endereços públicos **sem sessão naquela porta** é descartado, não encaminhado. Ele é contado à parte de um hairpin bem-sucedido, para que os dois casos sejam distinguíveis.

# Como conferir

```
show cgnat drops
```

O descarte de pacote sem sessão na porta aparece separado do hairpin que deu certo. Se o destino é o assinante B, confira também `show cgnat subscriber 100.64.0.6` para ver se ele tem sessão aberta naquela porta.

# Ver também

* [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) — a visão geral
* [Filtragem: quem pode responder](/s/wiki/doc/filtragem-quem-pode-responder-bHUDm3TWbc)
