# Pool: timeouts e limites por assinante

Esta página reúne os ajustes que controlam quanto tempo uma sessão dura e quanto cada assinante pode usar do pool. Todos são aplicados **no lugar**: mudar não derruba ninguém.


:::info
**Em poucas palavras:** os timeouts do pool sobrescrevem os globais; os limites (`max-sessions`, `max-session-rate`) protegem o pool de uma máquina infectada; o `utilisation-alarm` avisa antes de o bloco de um assinante esgotar.

:::

# Exemplo

```
prisma# [edit nat / cgnat / pool residencial] timeout udp 300
prisma# [edit nat / cgnat / pool residencial] max-sessions 2000
prisma# [edit nat / cgnat / pool residencial] max-session-rate 200
prisma# [edit nat / cgnat / pool residencial] utilisation-alarm 85
```


1. `timeout udp 300`: uma sessão UDP parada há 300 segundos sai da tabela, neste pool.
2. `max-sessions 2000`: cada assinante pode ter até 2000 sessões ao mesmo tempo.
3. `max-session-rate 200`: cada assinante pode abrir até 200 sessões novas por segundo.
4. `utilisation-alarm 85`: a caixa loga uma vez quando o bloco de um assinante chega a 85% de uso.

# Timeouts do pool

`timeout <tipo> <segundos>`, de `1` a `4294967295`. Ausente, o pool herda o global (em `nat` > `cgnat`).

Zero não é um timeout: é o valor que a caixa lê como "não mexa neste". Por isso ele é recusado na hora em que você digita, e não ignorado em silêncio.

| Tipo | O que expira |
|------|--------------|
| `udp` | sessões UDP  |
| `icmp` | sessões ICMP |
| `tcp-syn` | TCP meio-aberto |
| `tcp-transitory` | TCP em transição |
| `tcp-established` | TCP estabelecido |
| `gre` | o mapeamento GRE de uma chamada PPTP |
| `port-holddown` | quanto tempo uma porta liberada espera antes de ser reusada |
| `alg-expect` | quanto tempo uma porta de mídia anunciada espera |

`port-holddown` não é detalhe: reusar uma porta imediatamente faz o registro de quem a usava se sobrepor ao próximo dono.

# Limites por assinante

| Comando | Argumento | O que limita |
|---------|-----------|--------------|
| `max-blocks <n>` | `<1-255>` | quantos blocos um assinante pode segurar |
| `initial-allocation <portas>` | um número inteiro de blocos | quantas portas um assinante novo de um pool dinâmico recebe de uma vez |
| `block-stride <n>` | `<0-65535>` | distância entre os blocos de um mesmo assinante; `0` deixa o pool escolher |
| `max-sessions <n>` | `<0-4294967295>` | máximo de sessões simultâneas por assinante; `0` = ilimitado |
| `max-session-rate <n>` | `<0-4294967295>` | máximo de sessões novas por segundo, por assinante; `0` = ilimitado |
| `utilisation-alarm <pct>` | `<1-100>` | loga uma vez quando o bloco de um assinante atinge essa porcentagem |

* `max-sessions` e `max-session-rate` são a defesa contra uma máquina infectada consumindo o pool inteiro.
* `utilisation-alarm` avisa **antes** do esgotamento, não depois.
* `max-blocks`, `initial-allocation` e `block-stride` estão explicados com exemplos em [Pool: prefix-list, faixa de portas e reserva](/s/wiki/doc/pool-prefix-list-faixa-de-portas-e-reserva-eAA1Wnl7zp).

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a visão geral
* [Pool: bypass, encaminhamento de porta, filtro, MSS e ALGs](/s/wiki/doc/pool-bypass-encaminhamento-de-porta-filtro-mss-e-algs-b8jm5JYcL4) — a próxima página
