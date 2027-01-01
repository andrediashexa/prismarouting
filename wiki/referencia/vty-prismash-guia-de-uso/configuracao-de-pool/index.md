# Configuração de pool

Esta é a referência dos campos de um pool de CGNAT: o argumento, a faixa, o padrão e se a mudança derruba sessões. É para quem está criando um pool ou mexendo num que já carrega assinantes.


:::info
**Em poucas palavras:** um pool diz quais assinantes saem por quais endereços públicos, em blocos de portas. Antes de mudar qualquer campo, veja na tabela abaixo se ele **reconstrói o pool** (todas as sessões caem) ou se é **aplicado no lugar** (ninguém cai).

:::


:::info
Procurando **como fazer uma tarefa** (abrir porta, limitar um host, ampliar o pool)? Comece pelas [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2). Esta página é a referência campo a campo.

:::

# Os conceitos, em palavras simples

* **Pool** é a regra de tradução: de um lado os endereços privados dos assinantes (`prefix-inside`), do outro os endereços públicos por onde eles saem (`prefix-outside`).
* **Bloco de portas** é uma faixa seguida de portas de um endereço público, entregue inteira a um assinante. É como dar a cada morador de um prédio um conjunto de caixas de correio numeradas, em vez de anotar cada carta.
* **BPA** (*Bulk Port Allocation*) entrega os blocos **sob demanda**: quando o assinante precisa, ele recebe um bloco livre, e cada entrega é registrada. O registro é a prova de quem usou uma porta.
* **Determinístico** **calcula** o bloco por uma fórmula a partir da definição do pool. Não há registro de alocação: o assinante se acha pela configuração que estava em vigor.

O padrão da caixa é `mode deterministic`; o Prisma recomenda o **BPA**. Num pool BPA, configure a exportação do registro ([Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ)). A comparação completa está em [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa).

Observe no desenho o caminho de um pacote pelo pool: o destino em bypass sai sem tradução; o resto sai pelo endereço público, dentro do bloco do assinante.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        A["Assinante<br/><small>100.64.0.10</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial</small>"])
    subgraph inet["Internet"]
        B["Destino em bypass<br/><small>198.51.100.0/24</small>"]
        S["Qualquer outro destino"]
    end
    C[("Coletor de logs")]
    A -- "pacote com endereço privado" --> P
    P -- "sai sem tradução,<br/>sem alocar nada" --> B
    P -- "sai como 203.0.113.5<br/>usando o bloco 1024–1535" --> S
    P -. "BPA: um registro<br/>por bloco entregue" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Exemplo: um pool como a caixa grava

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
```


1. `pool residencial` cria o pool e entra nele. O nome tem até 63 caracteres.
2. `prefix-inside` diz quem são os assinantes.
3. `prefix-outside` diz por quais endereços públicos eles saem.
4. `block-size 512` dá a cada bloco 512 portas.
5. `policy interleaved` espalha vizinhos por endereços públicos diferentes.
6. `mode deterministic` calcula o bloco de cada assinante pela fórmula (o padrão).

`commit` funciona de dentro do pool, e depois dele você continua no pool. O prompt vira `prisma# [edit nat / cgnat / pool residencial] ` — ele nomeia o pool e os níveis em que ele está. `exit` volta para `cgnat`; `top` vai direto ao topo. A página [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) explica os níveis.

Mudar um pool exige a capacidade de CGNAT: uma conta `cgnat-operator` ou de administrador.

# A divisão que importa antes de tudo

Alguns campos **reconstroem o pool**: todas as sessões nele morrem no instante da aplicação. Outros são aplicados **no lugar**, num pool que está carregando tráfego.

| Reconstroem o pool — derrubam todas as sessões | Aplicados no lugar — sem impacto nas sessões |
|------------------------------------------------|----------------------------------------------|
| `inside`                                       | `timeout ...`                                |
| `outside`                                      | `max-blocks`                                 |
| `reserve`                                      | `block-stride`                               |
| `block-size`                                   | `bypass ...`                                 |
| `ports`                                        | `utilisation-alarm`                          |
| `policy`                                       | `max-sessions`                               |
| `mode`                                         | `max-session-rate`                           |
| `vrf`                                          | `tcp-mss`                                    |
| `outside-vrf`                                  | `filter`                                     |
|                                                | `alg ...`                                    |
|                                                | `forward ...`                                |
|                                                | `initial-allocation`                         |

(`inside` e `outside` aqui são os prefixos do pool, hoje escritos `prefix-inside` e `prefix-outside`.)

**A regra por trás:** os da esquerda mudam o **mapeamento** — qual endereço público e qual bloco de portas cada assinante recebe. Mudou o mapeamento, toda sessão existente virou inválida. Essas mudanças exigem `commit remap`.

Errar essa classificação é ruim nos dois sentidos. Um campo de mapeamento tratado como no-lugar nunca chega ao dataplane. Um campo no-lugar tratado como mapeamento **desconecta a base inteira de assinantes para desligar um ALG**.


:::warning
**Cuidado com** `**prefix-inside**` **e** `**prefix-outside**`**.** Mudar qualquer um dos dois reconstrói o pool e encerra todas as sessões dele, nos dois modos.

Num pool `mode deterministic` o custo é maior. O mapeamento é **aritmético, não uma tabela**: o endereço público e o bloco de portas de um assinante são *calculados* a partir da definição do pool. Então **mudar a definição muda a função**. Acrescentar um prefixo público move **todos** os assinantes naquele instante.

Nada é corrompido, e respostas passadas continuam resolvíveis pela configuração que estava em vigor. Mas todos os clientes caem de uma vez, e a máquina não reporta nada de anormal — porque nada de anormal aconteceu. Por isso o `commit` **recusa** uma mudança que remapeia assinantes até que ela seja pedida pelo nome, com `commit remap`.

:::

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [Pool: campos de mapeamento](/s/wiki/doc/pool-campos-de-mapeamento-MSfBd92hq8) | Prefixos, tamanho do bloco, faixa de portas, política, modo, VRF e reserva |
| [Pool: timeouts e limites por assinante](/s/wiki/doc/pool-timeouts-e-limites-por-assinante-yg0BZy7VJZ) | Timeouts do pool, quantos blocos e sessões cada assinante pode ter, alarme de uso |
| [Pool: bypass, encaminhamento de porta, filtro, MSS e ALGs](/s/wiki/doc/pool-bypass-encaminhamento-de-porta-filtro-mss-e-algs-b8jm5JYcL4) | O que não é traduzido, como abrir porta, o comportamento NAT, o MSS e os ALGs |
| [Pool NAT64: assinantes só IPv6](/s/wiki/doc/pool-nat64-assinantes-so-ipv6-17ba8jFwFF) | O pool com dentro IPv6, e o que muda nele |
| [Pool: prefix-list, faixa de portas e reserva](/s/wiki/doc/pool-prefix-list-faixa-de-portas-e-reserva-eAA1Wnl7zp) | Lados por prefix-list, a faixa de portas de um assinante, a reserva e os blocos extras |
| [Pool: remover um ajuste e o exemplo completo](/s/wiki/doc/pool-remover-um-ajuste-e-o-exemplo-completo-IOvTBrSpZc) | `no` em cada campo e um pool inteiro |

# Ver também

* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — estes campos aplicados a tarefas reais
* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — por que alguns campos derrubam sessão
* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) — o pool NAT64 posto no ar: rotas, PREF64, DNS64, registros e o par
