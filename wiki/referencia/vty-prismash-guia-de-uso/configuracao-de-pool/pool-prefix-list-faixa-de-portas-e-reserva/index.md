# Pool: prefix-list, faixa de portas e reserva

Esta página reúne os ajustes de um pool que pedem mais explicação: lados dados por prefix-list, a faixa de portas, quantas portas um assinante pode chegar a ter, a reserva e onde ficam os blocos extras. Ela faz parte de [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).


:::info
**Em poucas palavras:** um assinante começa com um bloco e, se encher, recebe outro. No **BPA** o bloco extra sai da lista de livres, e o `block-stride` diz onde ele cai. No **determinístico** não há bloco sobrando; o extra só existe se você guardar uma **reserva** com `reserve`.

:::

# Qual ajuste vale em qual modo

| Ajuste | `mode bpa` | `mode deterministic` |
|--------|----------|--------------------|
| `initial-allocation` | sim      | recusado           |
| `block-stride` | sim      | recusado           |
| `reserve` | recusado | sim                |

Cada um desses ajustes pertence ao modo em que tem efeito, e a caixa prefere recusar a guardar um ajuste que nunca valeria.

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [Pool: lados dados por prefix-list](/s/wiki/doc/pool-lados-dados-por-prefix-list-xuUzcIb2Do) | Como usar uma `ip prefix-list` no lugar dos prefixos digitados, e como a caixa a lê |
| [Pool: a faixa de portas (`ports`)](/s/wiki/doc/pool-a-faixa-de-portas-ports-4kPl06LEev) | Como a caixa confere as duas pontas de `ports` e a faixa contra o tamanho do bloco |
| [Pool: quantas portas um assinante pode ter](/s/wiki/doc/pool-quantas-portas-um-assinante-pode-ter-MaODAV2q9g) | `block-size`, `max-blocks` e `initial-allocation` juntos, e o custo em registros |
| [Pool: a reserva de um pool determinístico](/s/wiki/doc/pool-a-reserva-de-um-pool-deterministico-CKZn0XOCHE) | Como `reserve` dá blocos extras num pool determinístico, e o que custa |
| [Pool: onde ficam os blocos extras (`block-stride`)](/s/wiki/doc/pool-onde-ficam-os-blocos-extras-block-stride-FBqejXMZBe) | Blocos colados ou afastados num pool BPA, e o aviso com vários workers |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a página que reúne este assunto
