# replace pattern: trocar um texto em muitas linhas

Esta página mostra como trocar um valor que aparece em muitas linhas (um /30 que muda, uma VLAN renumerada) com um comando só, em vez de apagar e redigitar cada linha. É a palavra do Junos para isso.


:::info
**Em poucas palavras:** `replace pattern` troca uma expressão regular na candidata inteira, ou só dentro do nível em que você está. Com `| compare` no fim, só mostra o resultado, sem guardar. Nada chega ao equipamento antes do `commit`.

:::

# Exemplo comentado

Primeiro, o ensaio: `| compare` mostra a diferença e o veredito e **não guarda nada**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Sem o `| compare`, o resultado vai para a candidata. Aqui, dentro de um pool, a troca vale só para as linhas do pool:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

Como a troca muda **só a candidata**, `show configuration compare`, `commit check`, `commit confirmed` e `rollback` funcionam sobre o resultado como sobre linhas digitadas.

# A sintaxe

```
replace pattern <regex> with <substituto> [upto <n>] [| compare]
```

| Parte | O que faz |
|-------|-----------|
| `<regex>` | a expressão a procurar, no formato do Python. Um padrão com espaço, ou com uma `\|` que não é o pipe, vai entre aspas |
| `with <substituto>` | o texto novo; aceita `\1` para reaproveitar um grupo do padrão |
| `upto <n>` | troca só as `n` primeiras ocorrências, na ordem em que `show configuration` as mostra |
| `\| compare` | ensaio: mostra a diferença e o veredito, sem guardar nada |

A caixa diz quantas trocas fez.

# Onde vale

| Onde você está | O que é trocado |
|----------------|-----------------|
| no topo        | a candidata inteira |
| dentro de um nível (`nat` > `cgnat`, um pool, `router bgp 65000`, uma interface) | só as declarações **dentro** dele, nunca o cabeçalho do próprio nível |

# Três regras, pelo lado conservador

* **Um padrão nunca atravessa uma declaração.** Cada declaração é comparada sozinha, sem o recuo que a posiciona; `^` é o começo da declaração. Um padrão que casa com o vazio (`a*`) e um substituto que quebra a declaração em duas são recusados.
* `**!**` **não entra no padrão:** nesta VTY ele começa um comentário.
* **O nível não renomeia a si mesmo.** Dentro de `pool lab`, o `replace` não muda o nome `lab`. Quem renomeia é o `rename`, que segue as referências.

# O que é recusado, e como

O resultado passa pelas mesmas conferências de uma linha digitada: cada declaração alterada é conferida no nível dela pelo próprio prompt (o FRR incluído, para as linhas de roteamento) e depois vem o `commit check`. Se algo é recusado, **nada** fica na candidata, e a recusa diz a primeira linha que falha e por quê:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

Uma troca que deixa uma referência pendurada (a lista de um pool renomeada à mão com `replace`, por exemplo) é recusada pelo `commit check`, que diz o que ficou pendurado:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

O `commit check` só recusa pelo que **esta** troca causou. Se a candidata já não passava antes (um daemon parado, um pool pela metade), quem diz isso é o `commit`.

Pela API nada muda: o `ConfigService.Edit` aceita a linha como o prompt, e o `SetConfig` já recebe a candidata inteira.

# Próximo passo

[rename: renomear e seguir as referências](/s/wiki/doc/rename-renomear-e-seguir-as-referencias-QMVyX5QzyW)
