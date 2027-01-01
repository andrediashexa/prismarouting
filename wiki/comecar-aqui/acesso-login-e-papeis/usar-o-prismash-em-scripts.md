# Usar o prismash em scripts

Esta página mostra como chamar o `prismash` (a VTY) de fora de uma sessão interativa: um comando por vez, um lote de comandos ou um arquivo de configuração.

# As formas de invocar

```sh
prismash                       # sessão interativa
prismash -c "show cgnat pool"  # um comando e sai
prismash -c "cmd1" -c "cmd2"   # vários comandos em sequência
prismash --load [arquivo]      # aplica um arquivo de configuração salvo
```

* `--load` sem argumento usa `/etc/prisma-routing/prisma-routing.conf`. É o que roda no boot, pela `prisma-routing.service`.
* O código de saída é **1** se qualquer comando falhou, **0** caso contrário. Isso permite usar `prismash -c` em script sem depender de casar padrões de texto na saída.
* `prismash -c`, `ssh <caixa> "<comando>"` e uma saída que não vai para um terminal nunca param em `--More--`. A paginação só existe numa sessão interativa.

# O lote entra inteiro, ou nada entra

Se qualquer comando de uma mesma invocação `prismash -c` for recusado, o `commit` daquela invocação é recusado junto. A caixa nomeia os comandos que não entraram e **não aplica nada**:

```
error: invalid argument: block-size 16: expected 64-32768
error: refusing to commit: 1 statement(s) in this batch were refused
    block-size 16
    NOTHING was applied and this box is unchanged: the candidate this batch
    built is not the configuration it asked for
```

A razão é a mesma do `--load`, que recusa um arquivo inteiro em vez de aplicá-lo sem a linha que não entendeu. Um lote aplicado sem um de seus comandos deixa o seu script e a caixa descrevendo configurações diferentes, e essa diferença só aparece depois, para quem ler os dois.

O lote continua rodando até o fim, de propósito: assim todas as recusas aparecem de uma vez e você corrige todas antes de rodar de novo. Nada que venha depois alcança a caixa, porque a caixa só muda no `commit` e o `commit` foi recusado.


:::info
Isso vale só para `prismash -c`. Numa sessão interativa, quem está lendo a recusa decide o que fazer com ela, e o `commit` digitado depois é aplicado normalmente. Um `prismash -c` que só faz perguntas também não é afetado: não há `commit` nele.

:::

# Caminhos

| Caminho | Conteúdo |
|---------|----------|
| `/etc/prisma-routing/prisma-routing.conf` | Configuração salva, aplicada no boot |
| `/etc/prisma-routing/rollback/` | Revisões commitadas (as 20 mais recentes) |

As variáveis de ambiente `PRISMA_CONFIG` e `PRISMA_ROLLBACK` sobrescrevem esses caminhos.

Em arquivos de configuração, `!` inicia comentário: o resto da linha é ignorado.

# Como saber se deu certo

`prismash -c "show cgnat pool"; echo $?` mostra o pool e termina com `0`.

# Ver também

* Volte para [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U)
