# IPsec: filial atrás de NAT, com DHCP e renovação

Esta página mostra como montar o túnel quando a filial está atrás de NAT ou recebe o endereço por DHCP, e o que a caixa faz sozinha para manter o túnel de pé: renovar as chaves, detectar um par morto e aceitar um par que reiniciou.


:::info
**Em poucas palavras:** a filial tem `tunnel destination` e inicia; a matriz deixa `tunnel destination` de fora e aceita quem se autenticar, de onde vier. Com vários túneis assim, cada um precisa do seu `remote-id`.

:::

# Filial atrás de NAT ou com endereço dinâmico

O desenho mostra quem inicia e como a matriz encontra a filial mesmo quando o NAT muda de porta ou de endereço.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Filial Prisma</b><br/><small>tem tunnel destination</small>"])
    N["NAT na frente da filial<br/><small>pode trocar de porta<br/>ou de endereço</small>"]
    M(["<b>Matriz Prisma</b><br/><small>sem tunnel destination</small>"])
    F -- "inicia o IKE e manda<br/>keepalive a cada 10 s" --> N
    N -- "chega de 192.0.2.3:23391" --> M
    M -- "aceita quem se autentica,<br/>escolhe o túnel pelo remote-id<br/>e responde para onde o NAT mostra" --> N
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,M prisma
```

* **A matriz deixa** `**tunnel destination**` **de fora.** O túnel aceita o par que se autenticar, de onde ele vier, e segue o par quando o NAT dele muda de porta ou quando a linha dele muda de endereço.
* **Com vários túneis assim na mesma** `**tunnel source**`**, cada um precisa do seu** `**tunnel ipsec remote-id**`: é pela identidade que a caixa escolhe o túnel.
* **A filial é quem tem** `**tunnel destination**`**.** Ela inicia, e o NAT dela fica aberto pelos keepalives que a caixa envia a cada 10 segundos.


:::info
Medido em laboratório, com a filial atrás de um NAT que trocou primeiro de porta e depois de endereço: a matriz seguiu a filial nos dois casos sem ninguém mexer. Levou 12 segundos depois da troca de porta e 45 segundos depois da troca de endereço: o tempo até as próximas mensagens do IKE da filial.

:::

# A filial com endereço por DHCP

Na filial, `tunnel source <interface>` faz a origem ser o endereço que aquela interface tiver. Quando a concessão muda o endereço, a caixa:


1. reescreve a configuração do IKE com o endereço novo;
2. encerra a SA do IKE;
3. negocia de novo a partir do endereço novo.

A matriz, sem `tunnel destination`, aceita a filial de onde ela vier. Medido em laboratório: o tráfego voltou 9,5 a 11 segundos depois de o endereço mudar.


:::warning
**Sem** `**tunnel ipsec local-id**`**, a identidade da filial é o endereço dela, e muda junto.** Na matriz, deixe `remote-id` de fora ou dê à filial um `local-id` fixo.

:::

# Renovação, par morto e reinício

| Situação | O que a caixa faz |
|----------|-------------------|
| renovação das chaves | as SAs são renovadas sozinhas (`ike-lifetime`, `sa-lifetime`). Medido com renovações a cada 30 segundos, nos dois sentidos: no máximo 3 de 600 pings perdidos |
| par que parou de responder | com `dpd 10`, é dado como morto em cerca de 20 a 35 segundos. Com `tunnel destination`, a caixa tenta de novo sem parar até o par voltar; medido, o túnel voltou 4 segundos depois do caminho |
| par que reinicia e negocia de novo | é aceito na hora: a SA velha é descartada |

# Próximo passo

[IPsec: telas, monitoramento e recusas](/s/wiki/doc/ipsec-telas-monitoramento-e-recusas-HFdQcK7iTZ)
