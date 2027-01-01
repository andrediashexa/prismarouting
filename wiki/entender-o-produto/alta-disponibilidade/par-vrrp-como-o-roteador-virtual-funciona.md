# Par VRRP: como o roteador virtual funciona

Esta página mostra a configuração de um par ativo/standby e explica cada decisão dela. Para quem vai montar ou revisar um par.


:::info
**Em poucas palavras:** cada caixa tem um **roteador virtual VRRP** em cada lado (interno e público), com o mesmo `vrid` e prioridades diferentes. A caixa com maior prioridade segura o endereço e o MAC virtuais. O `track` derruba a prioridade quando o outro lado perde o cabo.

:::

# A configuração

Ativo/standby com VRRP nos dois lados, público e interno, **sem** sincronismo de sessão. É honesto sobre o que entrega: não preserva conexões, preserva endereços.

Em cada caixa, um roteador virtual por lado. O `**vrid**` (o número que identifica o roteador virtual) é o mesmo nas duas caixas; a prioridade é diferente:

```
interface enp1s0
 ipv4 address 100.64.3.252/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp2s0 decrement 150
 exit
interface enp2s0
 ipv4 address 200.150.0.11/24
 cgnat outside
 vrrp 2 address 200.150.0.254
 vrrp 2 priority 200
 vrrp 2 track enp1s0 decrement 150
 exit
```

| Linha | O que faz |
|-------|-----------|
| `ipv4 address ...` | O endereço **próprio** desta caixa naquela porta |
| `vrrp 1 address 100.64.3.254` | O endereço virtual que os assinantes usam como gateway |
| `vrrp 1 priority 200` | A prioridade desta caixa; a maior fica ativa |
| `vrrp 1 track enp2s0 decrement 150` | Se `enp2s0` cair, a prioridade baixa 150 |
| `vrrp 2 ...` em `enp2s0` | O mesmo do lado público: o endereço para onde o trânsito manda o pool |

Na outra caixa, os endereços dela e prioridade menor (100, por exemplo). Os assinantes apontam para `100.64.3.254` e o trânsito manda o pool para `200.150.0.254`. São endereços que **nenhuma das duas** possui como endereço próprio.

# Por que o VRRP roda no dataplane

Essa é a decisão inteira. O FRR traz VRRP, e o `keepalived` era a outra alternativa. Os dois rodam no Linux, que nesta caixa é o par `linux_cp`. Só que os pacotes não passam por esse par: passam pela interface do dataplane.

Um par montado no Linux moveria o endereço e deixaria a tabela de encaminhamento e o CGNAT na caixa que morreu. Por isso a caixa usa o plugin VRRP do próprio VPP, carregado em toda caixa.

# O MAC virtual: o CPE não precisa saber de nada

Quem assume o endereço assume junto o MAC `00:00:5e:00:01:<vrid>` e manda um **ARP gratuito** (um aviso na rede local: "este endereço agora está aqui"). O CPE continua mandando para o mesmo MAC, e o quadro passa a chegar na outra caixa.

Observe na conversa abaixo uma troca causada por uplink arrancado: o `track` baixa a prioridade da ativa, e a parceira assume sem o CPE mudar nada.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant C as CPE do assinante
    participant A as Prisma A (prioridade 200)
    participant B as Prisma B (prioridade 100)
    A->>B: Anúncio VRRP: estou ativa, prioridade 200
    Note over A: O uplink cai. O track baixa a prioridade para 50
    A->>B: Anúncio VRRP: prioridade 50
    Note over B: 100 é maior que 50: B assume
    B->>C: ARP gratuito: 100.64.3.254 agora está aqui
    C->>B: Continua mandando para o mesmo MAC virtual
```

# Próximo passo

* [Par VRRP: IPv6, track, ping e mudanças](/s/wiki/doc/par-vrrp-ipv6-track-ping-e-mudancas-tP0TlKFw8e)
