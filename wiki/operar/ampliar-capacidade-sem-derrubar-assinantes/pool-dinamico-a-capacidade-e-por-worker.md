# Pool dinâmico: a capacidade é por worker

Esta página explica por que um pool dinâmico (BPA) pode recusar um assinante mesmo com blocos livres, e como dimensionar levando isso em conta.


:::info
**Em poucas palavras:** num pool dinâmico, os blocos são repartidos entre os **workers** e cada assinante só tira bloco da fatia do próprio worker. Dimensione pela linha de `show cgnat pool` que diz quantos assinantes o pool atende seja qual for o endereço. O empréstimo entre fatias (`rebalance enable`) existe, mas vem desligado.

:::

# A conta é por worker

Um **worker** é um núcleo do processador dedicado a encaminhar pacotes. Num pool dinâmico, os blocos são repartidos entre os workers do dataplane, e cada assinante tira bloco só da fatia do próprio worker. Qual é a fatia dele é aritmética sobre o endereço interno, não um contador.

Por isso:

* um assinante pode ser recusado com blocos livres na fatia ao lado;
* a capacidade que o pool pode prometer é menor que o total de blocos.

# Dimensione pela linha certa

`show cgnat pool` diz esse número quando ele é menor que o total: uma linha com quantos assinantes o pool atende **seja qual for o endereço deles**, e o motivo (os blocos repartidos entre os workers). Dimensione por ela, não pelo total.

* A perda é **nula** quando o seu DHCP entrega endereços internos em sequência a partir do começo da faixa.
* A perda **pesa** em pool pequeno com muitos workers.

Para ver quantos blocos de cada fatia estão em uso, use `show cgnat blocks`.

# O empréstimo entre fatias: `rebalance`

O dataplane sabe emprestar um bloco de uma fatia para outra, mas isso vem **desligado**. `rebalance enable`, em `nat` > `cgnat`, liga. [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) diz quando vale a pena.

A demanda que o empréstimo lê é o número de assinantes **distintos** que a fatia recusou nos últimos cinco segundos e que ainda não têm bloco, e não a contagem de pacotes recusados.

O que foi medido numa bancada com carga desigual entre três workers:

| Com `rebalance` ligado | Resultado |
|----------------------|-----------|
| fatia lotada         | de 13-15% das sessões sem atendimento para 0,4% |
| fatias que emprestam | 7-9% das sessões recusadas de início (atendidas depois de 6-9 segundos, na mediana) e cerca de 1% sem atendimento |

Numa carga equilibrada ele não ajuda e pode piorar um pouco. Por isso continua desligado por padrão.

# Quando a resposta é capacidade

Se o seu pool dinâmico recusa com blocos livres e você prefere não emprestar, ou se todas as fatias estão cheias, a resposta é capacidade: mais endereços públicos ou um segundo pool, pelos caminhos das próximas páginas.

# Próximo passo

[Crescer o pool com parada: commit remap](/s/wiki/doc/crescer-o-pool-com-parada-commit-remap-OYqrQsnM2H)
