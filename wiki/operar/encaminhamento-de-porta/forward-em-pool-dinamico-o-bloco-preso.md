# Forward em pool dinâmico: o bloco preso

Esta página explica o que acontece quando você configura um forward num pool dinâmico: o bloco do assinante fica preso a ele, e isso tem custo e registro próprios.


:::info
**Em poucas palavras:** num pool dinâmico, o forward **prende o bloco** do assinante: ele não é devolvido por ociosidade nem entregue a ninguém enquanto o forward existir. O comando é o mesmo dos outros pools. `show cgnat blocks` mostra quantos blocos estão presos.

:::

# Por que o bloco fica preso

Num pool dinâmico, o bloco é entregue no primeiro fluxo e devolvido depois que o assinante fica ocioso. Uma porta fixada dentro dele seguiria o bloco para o próximo assinante. O forward continuaria funcionando e passaria a alcançar **outro cliente**, o que é pior do que não funcionar, porque nada parece quebrado.

Por isso o que fica preso não é a porta, é o **bloco**. Configurar um forward num pool dinâmico prende o bloco daquele assinante. Bloco preso **não é devolvido por ociosidade nem entregue a mais ninguém** enquanto o forward existir. Você continua informando só a porta pública.


:::info
Prender é permanente por definição, e o custo é esse: aquele bloco sai da rotatividade do pool. `show cgnat blocks` conta os blocos presos à parte dos blocos em uso, para você saber quanto do pool nenhuma ociosidade vai devolver.

:::

# Três recusas que você vai encontrar

| Recusa | O que fazer |
|--------|-------------|
| o bloco está **com outro assinante agora** (a recusa nomeia quem) | espere aquele cliente ficar ocioso, ou atenda este por outra porta ou pool. Tomar o bloco encerraria as sessões vivas dele |
| o assinante está **além da contagem de blocos do pool** | pool dinâmico é sobrevendido de propósito; para esse assinante não existe bloco. Amplie o conjunto público ou atenda-o por um pool que o alcance |
| a porta está **fora do bloco** daquele assinante | a mesma regra dos pools determinísticos: consulte o bloco antes de escolher a porta |

A recusa por bloco ocupado aparece já no `commit check`, antes de qualquer mudança no equipamento.

# Depois de um reinício

O bloco volta preso, sem você fazer nada. Qual bloco está preso não é um estado guardado à parte: é deduzido do próprio forward na configuração. Basta a configuração voltar, e não existe um segundo lugar para ficar desatualizado.

# No log

Prender um bloco é registrado como **alocação** e soltá-lo como **liberação**, exatamente como qualquer outro bloco (RFC 8158). O evento é do bloco, não do forward:

* um segundo forward dentro de um bloco já preso não gera outro registro;
* a liberação só sai quando o último forward do bloco é removido **e** o bloco volta de fato ao pool;
* se o assinante ainda tem sessões nele, o bloco vira um bloco dinâmico comum e sai depois, pela ociosidade, com a liberação dele.

Em modo dinâmico, o log é o único registro de quem segurou um bloco. Um bloco segurado por um ano sem registro é um mapeamento que ninguém consegue atribuir a um assinante depois, e aqui isso é obrigação legal.

Não há um registro separado para o "prender": a trilha de configuração já anota cada `forward` acrescentado ou removido, com o operador que o fez, e o bloco preso é deduzido dele.

Uma configuração é aplicada com os pools primeiro e a exportação depois, que é a ordem de todo boot. Por isso, quando a exportação é ligada, o equipamento **reanuncia como alocação** todos os blocos presos naquele instante. Sem isso, a caixa recém-reiniciada seguraria cada um deles sem registro nenhum.

# Como saber se deu certo

```
show cgnat blocks                    quantos blocos estão presos
show cgnat subscriber 100.64.0.5     diz que o bloco está preso por um forward
```

# Ver também

* [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) — a visão geral
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o registro de alocação e liberação
