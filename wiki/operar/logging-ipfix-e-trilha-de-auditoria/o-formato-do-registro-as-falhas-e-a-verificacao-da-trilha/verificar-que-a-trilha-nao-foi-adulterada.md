# Verificar que a trilha não foi adulterada

Esta página mostra como provar que a trilha de configuração não foi editada, e como ler cada tipo de problema que a verificação aponta.


:::info
**Em poucas palavras:** `show cgnat history verify` confere a corrente de resumos SHA-256 da trilha. Ele aponta alteração, remoção do meio e corte do fim separadamente. Para provar que o arquivo é o mesmo, compare o resumo do topo com uma cópia guardada fora da caixa.

:::

# Como a corrente funciona

Cada entrada da trilha carrega um número de sequência e um resumo SHA-256 sobre **o resumo anterior e o próprio texto**. É como um lacre numerado em que cada lacre depende do anterior: mudar um byte muda o resumo daquela entrada e de todas as seguintes. Uma alteração não pode ser "fechada" corrigindo só a linha em que está.

# Verificar


1. Rode a verificação:

   ```
   show cgnat history verify
     7 entries checked, chain intact
     head  seq 7 sha256 4e98de83…81f4
   ```
2. Compare o resumo do topo (`head`) com a cópia no seu syslog remoto ou na NMS (`prAuditHeadDigest`).

# Como ler os problemas

Três formas de uma trilha estar errada, reportadas **separadamente**:

| O que foi feito | O que é reportado |
|-----------------|-------------------|
| o texto de uma entrada foi alterado | `BROKEN at entry 2`: a entrada inteira, e que ela não bate com o próprio resumo |
| uma entrada foi removida do meio | `BROKEN before entry 4`: a sequência pula de 2 para 4 |
| entradas foram removidas do fim | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

A **sequência é conferida antes do resumo**, e essa ordem é o diagnóstico. Remover uma entrada também quebra o resumo da seguinte; um verificador que olhasse o hash primeiro reportaria toda remoção como alteração da linha inocente depois da lacuna, mandando quem investiga para uma linha que ninguém tocou.

## Entradas antigas e trilha sem corrente

* Entradas escritas antes da corrente existir continuam legíveis e são reportadas como **não cobertas**, nunca contadas como limpas.
* Um arquivo sem nenhuma entrada encadeada é reportado como `no chained entries: nothing here is covered`, nunca como íntegro, porque perder a corrente inteira é a primeira coisa que alguém tentaria.


:::info
**O que isso prova, e o que não prova.** Detecta uma trilha que foi **editada**, e diz onde. O que ele não faz é impedir alguém com acesso de escrita ao arquivo **e** a este algoritmo de reescrever a trilha inteira recalculando todos os resumos. Uma corrente que verifica prova que o arquivo não foi editado, não que é o mesmo arquivo. Compare o resumo do topo com a cópia no seu syslog remoto.

:::

# Como saber se deu certo

A saída diz `chain intact`, e o `sha256` do `head` é igual ao que você guardou fora da caixa.

# Ver também

* [O formato do registro, as falhas e a verificação da trilha](/s/wiki/doc/o-formato-do-registro-as-falhas-e-a-verificacao-da-trilha-srAsqjO9hm) — a visão geral
* [A trilha de configuração: quem mudou o quê](/s/wiki/doc/a-trilha-de-configuracao-quem-mudou-o-que-vUhsrZDfL6)
