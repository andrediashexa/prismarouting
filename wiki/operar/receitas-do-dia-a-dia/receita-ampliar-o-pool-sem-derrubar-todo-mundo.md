# Receita: ampliar o pool sem derrubar todo mundo

**Existe um caminho que não derruba ninguém**, e ele não é crescer o pool atual. Esta receita mostra esse caminho e, quando não houver escolha, como ampliar o pool existente numa janela.

# Por que não crescer o pool atual

Acrescentar um prefixo em `prefix-outside` muda a conta do mapeamento e move **todos** os assinantes ao mesmo tempo. Já um **segundo pool**, servindo uma fatia diferente do espaço de assinantes, tem o próprio mapeamento e não encosta no existente.

# O caminho sem parada: um segundo pool

```
configure
 nat
  cgnat
   pool residencial-2
    prefix-inside 100.64.4.0/22
    prefix-outside 45.170.16.0/26
    block-size 512
    policy interleaved
    mode deterministic
    exit
   exit
  exit
 commit
 exit
save
```

Assinantes novos são provisionados na faixa interna do pool novo. Os dois pools convivem indefinidamente, e cada um tem o próprio registro de auditoria.

# Quando ampliar o pool existente é inevitável: janela

```
show configuration compare
commit check                 valida sem tocar no equipamento
commit                       recusa, e imprime quantos se movem e para onde
commit remap                 aplica de fato
```

Os números saem do `commit check`, antes de aplicar, e o `commit` comum imprime os mesmos ao recusar. Não são estimativa: o dataplane roda a mesma conta que rodaria depois, então a contagem é exata e vem com dois assinantes de exemplo.


:::info
**Registre esse número no chamado:** é quantos clientes vão ligar.

:::

O procedimento completo dos dois caminhos, com o que muda e o que não muda, está em [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u).
