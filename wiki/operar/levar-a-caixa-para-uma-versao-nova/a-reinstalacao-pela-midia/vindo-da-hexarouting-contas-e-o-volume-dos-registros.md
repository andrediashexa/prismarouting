# Vindo da HexaRouting: contas e o volume dos registros

Esta página é para quem tem uma caixa rodando **HexaRouting**, o nome anterior do produto. Ela explica por que o pacote do Prisma Routing recusa essa caixa e o que fazer a mais na reinstalação para não perder contas nem o ano de guarda dos registros.


:::info
**Em poucas palavras:** nada migra sozinho. O caminho é a [reinstalação pela mídia](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa). Antes do `yes`: anote as contas e os papéis, e anote o UUID do disco dos registros, para montá-lo depois no caminho novo.

:::

# O pacote recusa, e por quê

O produto mudou de nome. **Nenhuma caixa rodando HexaRouting aceita o pacote de atualização do Prisma Routing**. Ele recusa antes de escrever qualquer coisa, dizendo isto:

```
This box runs HexaRouting, and this artifact installs Prisma Routing.

  The product was renamed and NOTHING MIGRATES.
```

A recusa é o ponto. Tudo o que uma caixa instalada carrega mudou de nome junto com o produto:

| Antes | Agora |
|-------|-------|
| `/etc/hexarouting/hexarouting.conf` | `/etc/prisma-routing/prisma-routing.conf` |
| `/etc/hexarouting/rollback/` | `/etc/prisma-routing/rollback/` |
| `hexarouting.service` e as demais unidades | `prisma-routing.service` e as demais |
| `hexash`, o shell de login das contas | `prismash` |
| grupos `hexa-admin` e `hexa-cgnat` | `prisma-admin` e `prisma-cgnat` |
| variáveis `HEXA_*` em `tune.env` | `PRISMA_*` |
| chaves de linha de comando `hexarouting.*` | `prisma-routing.*` |
| `/var/log/hexarouting` | `/var/log/prisma-routing` |

**Nada disso é migrado por nenhum programa.** Se os arquivos novos fossem instalados ao lado dos antigos, a caixa voltaria do próximo boot com a configuração antiga no disco, unidades novas que não a enxergam, interfaces que ninguém subiu e operadores cujo shell de login não existe mais.

**O caminho é a reinstalação pela mídia**, com os passos de [A reinstalação pela mídia](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa). Há duas coisas a mais, e as duas vêm antes de digitar `yes`.

# 1. Anote as contas do produto

Uma conta criada pela versão antiga tem `/usr/bin/hexash` gravado como shell no `/etc/passwd`, e esse arquivo não existe na caixa nova. A reinstalação já apaga as contas; o que importa é a lista.

**Anote quem tem conta e em qual papel antes de apagar o disco**, porque essa lista não sai de lugar nenhum depois.

# 2. Mantenha o volume dos registros

`/var/log/hexarouting` é um sistema de arquivos separado, com a trilha de configuração e o spill do exportador. A reinstalação **não o apaga**, desde que o disco dele fique de fora da instalação. Mas a caixa nova procura em `/var/log/prisma-routing`, e não vai olhar no caminho antigo.

O procedimento é do operador: um programa que renomeasse pontos de montagem sob obrigação de guarda seria uma migração de dados feita por quem não está olhando.


1. **Antes de reinstalar, anote qual disco é o dos registros e como ele está montado:**

   ```
   # findmnt -no SOURCE /var/log/hexarouting
   /dev/sdb1
   # blkid /dev/sdb1
   /dev/sdb1: UUID="...." TYPE="ext4"
   ```

   Anote o **UUID**, não o `/dev/sdb1`: nomes de disco mudam de boot para boot, e o UUID não.
2. **Instale a versão nova apontando a instalação só para o disco do sistema.** O instalador pergunta em qual disco instalar; o disco dos registros não é esse. Se a máquina tem espelho de registros, os dois discos do espelho ficam de fora.
3. **Na caixa nova, monte o volume antigo no caminho novo.** A caixa nova já criou `/var/log/prisma-routing` no disco do sistema; monte o volume antigo por cima:

   ```
   prisma> start shell
   # mkdir -p /var/log/prisma-routing
   # mount UUID=<o uuid anotado> /var/log/prisma-routing
   # ls /var/log/prisma-routing
   ```

   O `ls` tem que mostrar os arquivos do volume antigo: `config-history.log`, que é a trilha de configuração, e, se o exportador ficou devendo registros a um coletor, os arquivos de transbordo dele.
4. **Deixe isso gravado, ou o próximo boot volta sem os registros:**

   ```
   # echo "UUID=<o uuid anotado>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
   # systemctl daemon-reload
   # mount -a
   ```
5. **Confira no autoteste do próximo boot** (veja abaixo).

Os arquivos de registro em si não mudam de formato: o que estava escrito continua legível, e o ano de guarda que já corria continua correndo.

# Como saber se deu certo

No autoteste do próximo boot, a linha dos registros tem que dizer que o volume é um **sistema de arquivos separado**.


:::warning
Se ela disser que os registros estão no disco do sistema, o `mount` não pegou, e o que está sendo gravado ali vai embora junto com a próxima reinstalação.

:::

# Ver também

* [A reinstalação pela mídia](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa) — os passos da reinstalação
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — recriar as contas
