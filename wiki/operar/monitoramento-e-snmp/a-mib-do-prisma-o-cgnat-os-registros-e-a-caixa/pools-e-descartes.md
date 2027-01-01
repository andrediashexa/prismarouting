# Pools e descartes

Esta página descreve os objetos da MIB do Prisma para cada pool do CGNAT e para os descartes.


:::info
**Em poucas palavras:** uma linha por pool em `prPoolTable`. Dimensione por `prPoolGuaranteed` (o que o pool garante em qualquer worker), não pelo teto. Os motivos de descarte estão em `prDropTable`, com as mesmas palavras de `show cgnat drops`.

:::

# `prPoolTable`: uma linha por pool

Fica em `.10.1.1.<coluna>.<pool>`.

| Objeto | O que traz |
|--------|------------|
| `prPoolName`, `prPoolMode` | o nome e o modo: `deterministic(1)` ou `dynamic(2)`, que é o pool BPA. A MIB guarda a palavra antiga, e o número não mudou |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | o tamanho do bloco e quantos endereços de assinante e públicos o pool tem |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | quantos blocos o pool entrega, quantos assinantes ele comporta no teto e quantos ele **garante** em qualquer worker. É por este que se dimensiona |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | quantos assinantes e blocos estão em uso agora, e a porcentagem de blocos entregues |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | sessões abertas, portas alocadas e assinantes em 90% ou mais |
| `prPoolRefusals` | portas recusadas desde que o pool foi criado |
| `prPoolBlocksFree`, `prPoolPortsFree` | o que ainda **resta para entregar**: blocos que nenhum assinante tem, e as portas deles |

Sobre `prPoolBlocksFree` e `prPoolPortsFree`:

* bloco em **hold-down** (o tempo de espera antes de um bloco devolvido poder ser entregue de novo) ainda conta como em uso;
* a reserva não entra;
* portas ociosas dentro de um bloco que o assinante já tem não são portas livres.

# Descartes e sessões

* `**prDropTable**` (`.10.2`): uma linha por motivo, com o nó e o motivo nas mesmas palavras de `show cgnat drops`.
* `**prSessions**` (`.10.3.0`): o total de sessões da caixa.

# Próximo passo

[Registros de conexão, capacidade e HA](/s/wiki/doc/registros-de-conexao-capacidade-e-ha-NJh912Wuzp)
