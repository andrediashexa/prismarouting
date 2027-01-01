# O que acontece no boot

Esta página explica como a caixa aplica o arquivo salvo quando liga, o que faz ela recusar o arquivo inteiro e o que ela tolera. Leia antes de atualizar ou reiniciar uma caixa.


:::info
**Em poucas palavras:** no boot, uma linha que a VTY não entende faz a caixa **recusar o arquivo inteiro**. Três casos são tolerados: uma placa que sumiu, um `block-stride` sem efeito e palavras antigas que mudaram de nome.

:::

# Como o arquivo é carregado

A `prisma-routing.service` roda `prismash --load /etc/prisma-routing/prisma-routing.conf` depois que o VPP (o dataplane) aceita comandos.

O `--load` **recusa o arquivo inteiro** se houver uma linha que a VTY não consiga interpretar, em vez de aplicar o resto. Isso é deliberado. Rodando sem ninguém olhando, aplicar um arquivo *menos uma linha* deixaria a configuração em disco e a em execução diferentes, e alguém descobriria isso lendo as duas muito depois.

# O que o `--load` não recusa, e por quê

| Caso | O que a caixa faz |
|------|-------------------|
| **Uma placa que a caixa não tem** | o que depende dela fica esperando, o resto sobe, e `show configuration pending` lista o que ficou de fora (veja `this box has no interface <nome>` em [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE)) |
| **O** `**block-stride**` **de um pool** `**deterministic**`, que nunca teve efeito ali | o pool sobe como já rodava, e o log do boot diz `note: block-stride <n> dropped from pool <nome>`; até o próximo `save`, o arquivo em disco e a configuração em execução diferem por essa linha. A recusa `block-stride applies to bpa pools only` explica por quê |
| **Palavras antigas que mudaram de nome** | `mode dynamic` é lido como `mode bpa`, com a nota `note: 'mode dynamic' is now 'mode bpa' in pool <nome>`, e `radius` dentro de `pppoe` é lido como `aaa` > `radius`; o arquivo é regravado com a forma nova |

Um pool NAT64 escrito dentro de `cgnat`, ao contrário, é recusado: ele vai em `nat` > `nat64`, e a mudança não é automática.

# Como a recusa aparece

A recusa é lida no boot, num console de 80 colunas, então ela é quebrada em partes que cabem. O caminho do arquivo e a linha recusada saem **inteiros**, cada um na sua própria linha, para você conseguir copiar e procurar. O motivo vem em texto corrido embaixo.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

O mesmo formato vale quando o desfazer automático de um `commit confirmed` encontra uma linha assim no que ia voltar, e quando `rollback` não consegue ler uma revisão.


:::warning
**Antes de reiniciar uma caixa recém-atualizada, rode** `**save**`**.** Formas antigas que a versão nova não aceita mais (como a forma de uma linha só do CGNAT) fazem o boot recusar o arquivo inteiro. O `save` reescreve o arquivo na forma nova.

:::

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a visão geral
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — a ordem de boot que aplica o que foi salvo
