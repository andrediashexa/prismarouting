# rollback: voltar a uma configuração anterior

Esta página mostra como voltar a uma configuração que já esteve em vigor, ou descartar o que você editou. Use depois de um commit que deu errado.


:::info
**Em poucas palavras:** `rollback <n>` carrega uma revisão antiga na candidata, mas **não aplica**. Você revisa e aplica com `commit`, como qualquer outra edição. `rollback 1` é a volta do último commit.

:::

# Exemplo: desfazer o último commit

```
prisma# [edit] rollback 1
prisma# [edit] show configuration compare
prisma# [edit] commit
```


1. `rollback 1` carrega na candidata a revisão do commit anterior ao último. A caixa responde `load complete (revision 1)`.
2. `show configuration compare` mostra o que vai mudar.
3. `commit` aplica a volta.

# Os comandos

```
rollback <0-19>
```

| Comando | O que faz |
|---------|-----------|
| `rollback 0`, ou `rollback` sem número | descarta o que você editou e volta a candidata ao que está em vigor agora (`candidate reset to the running configuration`) |
| `rollback 1` | a revisão do commit anterior ao último — é a volta de um commit que deu errado |
| `rollback <2-19>` | revisões mais antigas, uma por commit |
| `show rollback` | as revisões guardadas: número, data e hora do commit em UTC, quantos commits atrás, e o `comment` quando houve um |

* Depois de carregar uma revisão, a caixa responde `load complete (revision <n>)` e sugere o próximo passo: `show configuration compare` para revisar, `commit` para aplicar.
* Um número que não tem revisão é recusado com `revision <n> does not exist`.

# Quantas revisões e onde ficam

São mantidas as **20 revisões** mais recentes, em `/etc/prisma-routing/rollback/`. Cada `commit` que aplica alguma coisa grava uma e empurra as outras uma posição para trás.

# Onde o `rollback` funciona

* No modo operacional: ali ele já **entra no modo de configuração**, com a revisão como candidata.
* Em qualquer nível do modo de configuração, **menos** dentro de um pool, de uma conta (`user`) ou de um usuário SNMP (`snmp-user`). Nesses três, dê `exit` antes. Ali ele nem é oferecido, porque trocaria a candidata que o bloco está editando.

Quando `rollback` não consegue ler uma revisão, a mensagem mostra o caminho e a linha inteiros, e o motivo quebrado embaixo (o mesmo formato da recusa do boot, em [O que acontece no boot](/s/wiki/doc/o-que-acontece-no-boot-DdngLhbvAg)).

# Como saber se deu certo

Depois do `commit`, `show configuration compare` responde `no differences`, e `show rollback` mostra a nova revisão no topo.

# Próximo passo

* [save: gravar para sobreviver ao reboot](/s/wiki/doc/save-gravar-para-sobreviver-ao-reboot-pHipMPPeDb)
