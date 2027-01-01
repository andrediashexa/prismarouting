# commit check: conferir antes de aplicar

Esta página explica o `commit check`, o comando que responde *"isso passa na validação?"* antes de aplicar. Use sempre antes de um `commit` numa janela de manutenção.


:::info
**Em poucas palavras:** o `commit check` confere a candidata inteira sem tocar no equipamento. Ele diz quantos assinantes seriam remapeados e o que não conseguiu conferir. Um `check` aprovado **não garante** que o `commit` vai passar: o roteamento ainda decide coisas no `commit`.

:::

# Exemplo

```
prisma# [edit] commit check
```

Só comandos de leitura vão para o dataplane. Nada muda na caixa.

# Ele diz quem seria remapeado

É a razão de existir de perguntar antes:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

* A conta não é estimativa: quem faz é o dataplane, com as duas definições e a mesma aritmética que rodaria depois.
* Não é recusa — o `check` não aplicou nada, então não há o que recusar. É o aviso que o comando existe para dar. Quem recusa é o `commit` comum (veja [commit remap e commit diverge](/s/wiki/doc/commit-remap-e-commit-diverge-mudancas-que-movem-assinantes-FiwjkFJDQ0)).
* Uma mudança que não move ninguém não imprime nada disso. Aviso que aparece sempre é aviso que ninguém lê.

# Ele diz o que não verificou

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

* A contagem é das sentenças que a caixa repassou ao roteamento sem ler.
* `show configuration` e `show this` mostram **quais** são, marcadas com `<- not checked`.
* O `commit` comum não diz nada sobre isso, de propósito. Repassar sentença é o caso normal aqui, e um aviso em todo commit vira um aviso que ninguém lê — inclusive o aviso que importa, o de que o roteamento não guardou o que foi aplicado.

Antes, esse comando dizia apenas *"configuration check succeeds"*, o que prometia mais do que ele tinha conferido. Numa janela de manutenção é essa frase que decide se a pessoa segue em frente.

# O que o `check` não garante: o roteamento

Cada sentença de roteamento — prefix-list, route-map, vizinhos BGP — é conferida pela gramática do próprio roteamento **no momento em que é digitada**, dentro do bloco em que você está. Uma sentença que o roteamento não aceita é recusada ali mesmo, com as palavras dele, e nada entra na candidata.

O que essa conferência não vê é o que só faz sentido diante da configuração inteira, e isso o roteamento só decide no `commit`.


:::warning
**Um** `**commit check**` **aprovado não garante que o** `**commit**` **seguinte vai passar.**

:::

As recusas do `commit` não são todas iguais:

| Tipo de recusa | O que fica aplicado |
|----------------|---------------------|
| A maioria — o travamento de SSH, um route-map que não existe, um pool que o dataplane recusaria | nada: a caixa fica inteira como estava, e a candidata também |
| A leitura de volta do roteamento (o FRR recebeu e não guardou) | **o resto do commit está em efeito** — o CGNAT e a configuração da própria caixa; a volta é `rollback 1`, e a própria mensagem diz isso |
| Uma linha de **route-map** ou de **lista** (prefix-list, community-list, as-path) que o daemon recusou | nada: o commit **volta atrás sozinho** |

**Por que route-map e lista voltam atrás sozinhos.** Uma linha que o daemon recusou depois de a conferência de sintaxe aceitar fica no texto da configuração do roteamento, palavra por palavra, mas a cláusula roda sem ela — sem o `set`, ou casando mais do que foi escrito — em rotas de verdade. Por isso o `commit` lê o que cada daemon que aplica o route-map está rodando de fato. Se nenhum deles roda a linha, ele recusa, nomeia a linha e põe o estado anterior de volta. Vale para o route-map que você digita e para o que a política compila:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

Um route-map usado ao mesmo tempo por um vizinho BGP e por uma redistribuição do OSPF pode ter `set community`: o OSPF não roda essa linha, o BGP roda, e o commit passa.

# Próximo passo

* [commit remap e commit diverge: mudanças que movem assinantes](/s/wiki/doc/commit-remap-e-commit-diverge-mudancas-que-movem-assinantes-FiwjkFJDQ0)
