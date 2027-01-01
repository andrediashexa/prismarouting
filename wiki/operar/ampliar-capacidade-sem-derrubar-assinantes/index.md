# Ampliar capacidade sem derrubar assinantes

Esta página mostra como acrescentar capacidade a um CGNAT em produção. Existe um caminho que derruba todos os assinantes do pool e um que não derruba ninguém; aqui você vê os dois e quando cada um se aplica.


:::info
**Em poucas palavras:** num pool determinístico, o endereço e o bloco de cada assinante são **calculados** por uma fórmula. Crescer o pool muda a fórmula e derruba todas as sessões dele. Para não derrubar ninguém, acrescente a capacidade como **um segundo pool**, com outra faixa de assinantes. Antes de qualquer mudança, rode `commit check`.

:::

# Por que ampliar é perigoso aqui

Num pool **determinístico**, o mapeamento é `índice do assinante → (endereço público, bloco de portas)`, **calculado** a partir dos conjuntos de endereços do pool, do tamanho do bloco, da faixa de portas e da política. Pense numa divisão: o assinante número N cai no endereço e no bloco que a conta manda.

Qualquer coisa que mude o **divisor** (por exemplo, a quantidade de endereços públicos) muda a resposta para quase todo mundo. Cada assinante muda de endereço ou de bloco, e toda sessão do pool termina.

# Os dois caminhos

| Caminho | Quem cai | Quando usar |
|---------|----------|-------------|
| [Crescer o pool com `commit remap`](/s/wiki/doc/crescer-o-pool-com-parada-commit-remap-OYqrQsnM2H) | **todas** as sessões do pool, no instante do commit | pool pequeno, janela acordada, ou o segundo pool não pode ser arranjado |
| [Acrescentar um segundo pool](/s/wiki/doc/crescer-sem-parada-um-segundo-pool-ngEczHqcpH) | ninguém  | quando dá para reservar uma faixa nova do espaço de assinantes para a capacidade nova |

# O que não muda, mesmo no pior caso

* **Respostas passadas continuam resolvíveis.** A trilha registra a definição completa, datada em UTC, a cada mudança. Um pedido sobre o mês passado é respondido com a definição do mês passado.
* **Nada é corrompido.** Sessões terminam; elas não ficam erradas.
* **O log continua completo.** No modo dinâmico, os eventos de alocação e liberação não são afetados, e trocar o pool fecha com uma liberação cada bloco que ele segurava. No determinístico não há nenhum a afetar, a não ser os blocos entregues de uma `reserve`, que também são fechados.

# O que não é oferecido, de propósito

* **Migração graciosa.** Não existe modo em que sessões antigas mantêm o mapeamento antigo enquanto as novas usam o novo. Isso significaria dois mapeamentos para um assinante, e a **aritmética reversa** (a conta que recupera o assinante a partir do endereço público e da porta, razão de existir do modo determinístico) não saberia distingui-los. Uma caixa que respondesse a uma ordem judicial com *"depende de qual das duas definições estava em vigor para aquela sessão específica"* teria aberto mão do que foi construída para oferecer.
* **Crescimento automático de capacidade.** Pelo mesmo motivo: um mapeamento que muda sem alguém mandar é um mapeamento que ninguém consegue reconstruir.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [O que cada mudança move](/s/wiki/doc/o-que-cada-mudanca-move-cmYOvVbJTR) | Quais ajustes do pool re-mapeiam assinantes e quais são aplicados no lugar |
| [Medir antes: commit check](/s/wiki/doc/medir-antes-commit-check-31KKbAlGvr) | Quantos assinantes vão se mover, antes de aplicar |
| [Pool dinâmico: a capacidade é por worker](/s/wiki/doc/pool-dinamico-a-capacidade-e-por-worker-HyZamHyZeh) | Por que um pool BPA recusa com blocos livres, e o `rebalance` |
| [Crescer o pool com parada: commit remap](/s/wiki/doc/crescer-o-pool-com-parada-commit-remap-OYqrQsnM2H) | O procedimento numa janela de manutenção |
| [Crescer sem parada: um segundo pool](/s/wiki/doc/crescer-sem-parada-um-segundo-pool-ngEczHqcpH) | O procedimento que não derruba ninguém |

# Como saber se deu certo

```
show cgnat pool
show cgnat subscriber <ip de cada pool>
show cgnat history
```


:::success
Cada pool listado com a definição esperada, um assinante de cada um devolvendo o bloco previsto, e a trilha registrando a mudança com o operador que a fez. Num pool dinâmico, `show cgnat blocks` volta a contar alocações depois da mudança.

:::

# Ver também

* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — a aritmética que torna isso inevitável
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — a conta de endereços públicos
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — por que `commit remap` existe
