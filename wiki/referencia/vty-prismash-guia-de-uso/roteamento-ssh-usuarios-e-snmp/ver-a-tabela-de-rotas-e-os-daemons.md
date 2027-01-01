# Ver a tabela de rotas e os daemons

Esta página mostra como ver o que a caixa encaminha de fato, e quais programas de roteamento estão rodando. Use quando o tráfego não passa e a rota "parece estar lá".


:::info
**Em poucas palavras:** use `show route`, não `show ip route`. `show route` responde pela tabela que encaminha pacotes (a do VPP). `show ip route` responde pela tabela do FRR, que pode estar certa enquanto a caixa descarta o tráfego. Para comparar as duas, `show route verbose`.

:::

# Três tabelas, uma que encaminha

Três tabelas guardam rotas nesta caixa, e só uma encaminha pacote. A **RIB** é a lista de rotas que o roteamento decidiu; a **FIB** é a tabela usada para encaminhar.

Observe no desenho que cada comando pergunta a uma tabela diferente, e que a rota precisa atravessar duas cópias até chegar a quem encaminha.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Dentro da caixa"]
        F["RIB do FRR<br/><small>o que o roteamento decidiu</small>"]
        K["FIB do kernel<br/><small>o que o FRR instalou</small>"]
        V(["<b>FIB do VPP</b><br/><small>o que encaminha pacotes</small>"])
    end
    A["show ip route"]
    B["show route"]
    F -- "o FRR instala<br/>no Linux" --> K
    K -- "copiada para o dataplane<br/>(netlink / linux_nl)" --> V
    A -. "pergunta aqui" .-> F
    B -. "pergunta aqui" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class V prisma
```

# Qual comando usar

| Comando | Responde a partir de | Use quando |
|---------|----------------------|------------|
| `show route` | **FIB do VPP**       | é a pergunta normal: o que esta caixa encaminha |
| `show route verbose` | as duas, comparadas  | o tráfego não passa e a rota "está lá" |
| `show route <prefixo>` | as duas, para um destino | investigar um destino específico |
| `show ip route` | RIB do FRR (repassado ao `vtysh`) | conferir o que o FRR decidiu, não o que a caixa faz |

# Exemplo

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

As colunas têm a largura do que a caixa tem de fato. Quando uma rota não cabe no console — um prefixo IPv6 longo, por exemplo —, cada rota vira um pequeno bloco, com `via:`, `on:` e `kind:` em linhas próprias, em vez de uma tabela que o terminal quebraria no meio.


:::warning
`show ip route` responde pela tabela do FRR. Numa caixa que está descartando o tráfego, a rota aparece **presente e correta** ali — porque quem encaminha é a FIB do VPP, e a resposta do FRR não diz nada sobre a rota ter chegado lá.

Quando o tráfego não passa e a rota parece certa, use `show route verbose`: ele compara as duas e marca onde discordam.

:::

# Como ler a comparação

A coluna VPP diz o que o VPP **tem** — `forward`, `connected`, `local`, `neighbour`, `drop` ou `absent` — e não sim/não. Um prefixo que o VPP descarta de propósito e um que ele nunca ouviu falar são situações diferentes, com causas diferentes.

Endereços locais e rotas por interfaces que o VPP não possui — a de gerência, por exemplo — **não** são marcadas como discordância. Elas estão no FRR e ausentes da FIB corretamente e para sempre.

# Quais daemons rodam

Cada protocolo é um programa (daemon) separado do FRR:

| Daemon | Quando roda |
|--------|-------------|
| `zebra`, `mgmtd`, `staticd` | sobem sempre |
| `bgpd`, `ospfd`, `ospf6d`, `isisd` | habilitados pelo instalador — o pacote do Debian os traz desligados, e uma caixa instalada sem isso oferecia os protocolos no VTY sem rodar nenhum |
| `bfdd` (sessões BFD) | ligado pelo próprio contêiner de roteamento ao subir; por isso chega também por uma atualização de correção, mas só a partir do próximo reboot |

`commit check` recusa um `router <protocolo>` cujo daemon não está de pé:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

O autoteste de boot informa quais estão respondendo.

# Próximo passo

* [Três armadilhas de roteamento](/s/wiki/doc/tres-armadilhas-de-roteamento-LQIpO8dYRR)
