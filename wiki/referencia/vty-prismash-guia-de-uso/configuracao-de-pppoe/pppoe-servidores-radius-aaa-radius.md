# PPPoE: servidores RADIUS (aaa > radius)

Esta página explica o bloco `aaa` > `radius`: quais servidores autenticam os assinantes, em que ordem são usados, para onde vai a contabilização e como os segredos são guardados.


:::info
**Em poucas palavras:** cadastre até 8 servidores com `server`. No modo `failover` (o padrão) vai sempre ao de menor `priority`; um servidor que não responde fica de fora por um tempo, e só **um** assinante sente a espera. Mudar este bloco não derruba sessões, salvo o primeiro servidor e o `dynamic-authorization`.

:::

# Um exemplo comentado

```
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] server 192.0.2.20 secret <segredo> role acct priority 3
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
```


1. `192.0.2.10` é tentado primeiro; `192.0.2.11` entra se ele não responder. Os dois autenticam e recebem contabilização.
2. `192.0.2.20` com `role acct` só recebe contabilização.
3. `dynamic-authorization listen 10.0.0.1`: a caixa passa a receber Disconnect e CoA nesse endereço, na porta 3799.
4. `dynamic-authorization client 192.0.2.10 ...`: só esse servidor, com esse segredo, pode mandá-los.

# As declarações

## Servidores

| Declaração | O que faz |
|------------|-----------|
| `server <endereço> secret <segredo> [auth-port <n>] [acct-port <n>] [role auth\|acct\|both] [priority <1-255>]` | Um servidor. Até 8. Detalhes logo abaixo. |
| `mode failover` ou `mode round-robin` | Como os servidores são usados. `failover`, se omitido. |
| `nas-identifier <nome>` | O NAS-Identifier enviado (o nome com que a caixa se apresenta ao RADIUS). `prisma-routing`, se omitido. |

As opções do `server`:

* **Portas:** 1812 (autenticação) e 1813 (contabilização), se omitidas.
* `role auth` só autentica; `role acct` só recebe contabilização; `both` (o padrão) faz os dois.
* `priority`: o menor é tentado primeiro. Sem ela, o servidor vai depois do último.

## Tempos

| Declaração | O que faz |
|------------|-----------|
| `timeout <1-60>` | Segundos que um pedido espera resposta. 3, se omitido. |
| `retries <0-10>` | Reenvios ao mesmo servidor antes de passar ao próximo. 1, se omitido. |
| `dead-time <1-3600>` | Segundos que um servidor que não respondeu fica de fora. 30, se omitido. |
| `interim-interval <segundos>` | Atualizações intermediárias de contabilização: 0 (nenhuma) ou 60 a 86400. 300, se omitido. |

## Disconnect, CoA e planos por nome

| Declaração | O que faz |
|------------|-----------|
| `dynamic-authorization listen <endereço> [port <n>]` | Onde a caixa recebe Disconnect e CoA (RFC 5176). Porta 3799, se omitida. |
| `dynamic-authorization client <endereço> secret <segredo>` | Um servidor que pode mandar Disconnect e CoA, com o segredo dele. Até 16. |
| `rate-profile <nome> down <taxa> up <taxa>` | As taxas que um `sub-qos-policy` do `Cisco-AVPair` com esse nome quer dizer. Até 64. |

**CoA** (Change of Authorization) é o pedido que o RADIUS manda para mudar uma sessão de pé; **Disconnect** é o que a derruba. O uso dos dois e do `rate-profile` está em [PPPoE: Disconnect e CoA](/s/wiki/doc/pppoe-disconnect-e-coa-KTUMht70Rr) e em [PPPoE: limite de banda pelo RADIUS](/s/wiki/doc/pppoe-limite-de-banda-pelo-radius-Npq9aUds0B).

# Como os servidores são escolhidos

## `failover` (o padrão)

Veja no diagrama o que acontece quando o primeiro servidor morre: só o primeiro assinante espera.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant R1 as RADIUS priority 1
    participant R2 as RADIUS priority 2
    P->>R1: Pedido do assinante X
    Note over P,R1: sem resposta em timeout segundos,<br/>reenviado retries vezes
    P->>R2: O mesmo pedido vai ao seguinte
    R2-->>P: Resposta: X conecta
    Note over P,R1: R1 fica de fora por dead-time segundos
    P->>R2: Pedido do assinante Y, direto ao seguinte
    R2-->>P: Resposta: Y conecta sem esperar
    Note over P,R1: passado o dead-time, R1 volta a ser o primeiro
```

* Todo pedido vai ao servidor de menor `priority`.
* Se ele não responde em `timeout` segundos, `retries` vezes, o pedido vai ao seguinte. O que não respondeu fica de fora por `dead-time` segundos: o próximo assinante já vai direto ao seguinte.
* Com os padrões, um servidor morto custa 6 segundos a **um** assinante e nenhum aos outros.
* Passado o `dead-time`, ele volta a ser o primeiro.
* Dois servidores com a mesma `priority` dividem a carga entre si.

## `round-robin`

Cada pedido vai ao próximo servidor ativo, em rodízio. Os Accounting-Start também se revezam; os Interim e o Stop de uma sessão vão sempre ao servidor que recebeu o Start dela.

## A contabilização

* Ela segue a mesma escolha, entre os servidores que recebem contabilização.
* Os Interim e o Stop de uma sessão vão ao servidor que recebeu o Start dela, enquanto ele responder.
* Sem nenhum servidor de contabilização (todos `role auth`), a contabilização fica desligada, e o `show pppoe summary` diz isso.
* **Uma sessão nunca é derrubada porque a contabilização ficou sem resposta.**

# Os segredos

O segredo de cada servidor e de cada `client` fica na configuração salva, para que um `rollback` consiga restaurá-lo. Ele **nunca aparece numa tela**:

* `show running-config`, `show configuration` e `show configuration compare` mostram `<set, not shown>`;
* num `compare`, trocar o segredo aparece como uma linha removida e uma acrescentada, nenhuma das duas com o valor;
* a senha de um `local-user` é tratada do mesmo jeito.

Um segredo com espaço, vírgula, aspas ou `#` é recusado já na hora em que se digita: ele quebraria a configuração gerada.

# Como saber se deu certo

```
prisma> show pppoe summary
```

Cada servidor aparece na lista. Um que o plano de controle deu como fora aparece com `failed`. As quedas e as voltas também ficam em `show log kind radius` (veja [PPPoE: o registro do plano de controle](/s/wiki/doc/pppoe-o-registro-do-plano-de-controle-xAMGenb2il)).

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a visão geral
* [PPPoE: o que o commit recusa](/s/wiki/doc/pppoe-o-que-o-commit-recusa-bai7HUtjjz) — as recusas do `aaa` > `radius` também estão lá
