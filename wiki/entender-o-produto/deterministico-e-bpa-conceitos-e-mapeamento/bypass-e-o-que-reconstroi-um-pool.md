# Bypass e o que reconstrói um pool

Esta página diz qual tráfego sai sem tradução e quais mudanças de configuração derrubam um pool. Leia antes de alterar um pool que já tem tráfego.


:::info
**Em poucas palavras:** `bypass` faz um prefixo sair sem tradução e **sem gastar porta**. Mudar o **mapeamento** reconstrói o pool (e derruba as sessões); mudar o resto é aplicado com o pool passando tráfego.

:::

# Tráfego que não é traduzido

O `bypass` faz um prefixo sair sem tradução e, o que importa tanto quanto, **sem alocar nada**.

A segunda metade é a que costuma faltar em outros equipamentos. Um bypass aplicado *depois* da alocação sai sem tradução, mas já consumiu uma porta do bloco de um assinante que nunca precisou dela. Aqui as duas propriedades (não traduzir e não alocar) são verificadas sobre o pacote.

Tráfego de um assinante destinado **à própria caixa** (o gateway, o endereço do uplink, o SSH ou o DNS dela) também passa sem tradução e sem sessão.

# O que muda sem reconstruir o pool

A regra: **muda o mapeamento → reconstrói; não muda → aplica no lugar.** Reconstruir derruba as sessões do pool.

| Reconstrói o pool (é mapeamento) | Aplicado num pool com tráfego |
|----------------------------------|-------------------------------|
| Prefixo: `prefix-inside` e `prefix-outside`, ou o que as listas de `prefix-list-inside` e `prefix-list-outside` resolvem | Timeouts                      |
| `block-size`, `ports`            | ALGs                          |
| `policy`, `mode`                 | Limites                       |
| `vrf`, `outside-vrf`             | MSS                           |
| `reserve`                        | Bypass, encaminhamentos       |
| Num pool NAT64: `subscriber-length` e `nat64-prefix` | `max-blocks`, `initial-allocation` |

Mudar uma prefix-list que um pool usa reconstrói esse pool, como mudar o prefixo digitado.

Isso não é otimização, é correção. Derrubar a base inteira de assinantes para desligar um ALG, limitar uma máquina infectada ou dar uma porta de entrada a um cliente não é mudança que alguém pediria.

# Ver também

* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — a visão geral
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — onde a teoria vira campo configurável
