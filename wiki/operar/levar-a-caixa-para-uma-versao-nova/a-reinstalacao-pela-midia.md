# A reinstalação pela mídia

Como levar a caixa para uma versão nova reinstalando pela mídia. Esta página faz parte de [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X).

# A reinstalação pela mídia


:::warning
**Reinstalar apaga o disco inteiro, inclusive o volume de log.**

Esse volume guarda a trilha de configuração - o que permite dizer qual definição de pool estava em vigor num instante passado, e sem ela a resposta a um ofício sobre o mês passado deixa de ser sustentável - e o spill do exportador, que são registros que o coletor ainda não recebeu - e, numa caixa que é o BNG, o histórico de sessões PPPoE, que diz quem segurava cada endereço interno. Os registros de bloco em si não ficam aqui: a caixa os exporta.

Eles morrem na reinstalação e **nenhum comando deste produto os traz de volta**. Uma caixa reinstalada continua respondendo pelo ano de guarda que já corria.

:::

## Da HexaRouting para o Prisma Routing: o pacote recusa, e por quê

O produto mudou de nome. **Nenhuma caixa rodando HexaRouting aceita o pacote de atualização do Prisma Routing** — ele recusa antes de escrever qualquer coisa, dizendo isto:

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

**O caminho é a reinstalação pela mídia**, com os passos que já estão nesta página. Duas coisas a mais, e as duas antes de digitar `yes`:

### As contas do produto precisam ser criadas de novo

Uma conta criada pela versão antiga tem `/usr/bin/hexash` gravado como shell no `/etc/passwd`, e esse arquivo não existe na caixa nova. A reinstalação já apaga as contas — o que importa é a lista: **anote quem tem conta e em qual papel antes de apagar o disco**, porque ela não sai de lugar nenhum depois.

### O volume dos registros: como manter o ano de guarda

`/var/log/hexarouting` é um sistema de arquivos separado, com a trilha de configuração e o spill do exportador. A reinstalação **não o apaga**, desde que o disco dele fique de fora da instalação — mas a caixa nova procura em `/var/log/prisma-routing`, e não vai olhar no caminho antigo.

O procedimento é este, e é do operador: um programa que renomeasse pontos de montagem sob obrigação de guarda seria uma migração de dados feita por quem não está olhando.

**1. Antes de reinstalar, anote qual disco é o dos registros e como ele está montado:**

```
# findmnt -no SOURCE /var/log/hexarouting
/dev/sdb1
# blkid /dev/sdb1
/dev/sdb1: UUID="...." TYPE="ext4"
```

Anote o **UUID**, não o `/dev/sdb1`: nomes de disco mudam de boot para boot, e o UUID não.

**2. Instale a versão nova apontando a instalação só para o disco do sistema.** O instalador pergunta em qual disco instalar; o disco dos registros não é esse. Se a máquina tem espelho de registros, os dois discos do espelho ficam de fora.

**3. Na caixa nova, monte o volume antigo no caminho novo.** A caixa nova já criou `/var/log/prisma-routing` no disco do sistema; monte o volume antigo por cima:

```
prisma> start shell
# mkdir -p /var/log/prisma-routing
# mount UUID=<o uuid anotado> /var/log/prisma-routing
# ls /var/log/prisma-routing
```

O `ls` tem que mostrar os arquivos do volume antigo: `config-history.log`, que é a trilha de configuração, e, se o exportador ficou devendo registros a um coletor, os arquivos de transbordo dele.

**4. Deixe isso gravado, ou o próximo boot volta sem os registros:**

```
# echo "UUID=<o uuid anotado>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
# systemctl daemon-reload
# mount -a
```

**5. Confira no autoteste do próximo boot.** A linha dos registros tem que dizer que o volume é um sistema de arquivos separado. Se ela disser que os registros estão no disco do sistema, o `mount` não pegou, e o que está sendo gravado ali vai embora junto com a próxima reinstalação.

Os arquivos de registro em si não mudam de formato: o que estava escrito continua legível, e o ano de guarda que já corria continua correndo.

## O que não sobrevive

| O que | Sobrevive à reinstalação? |
|-------|---------------------------|
| A configuração em vigor | **Não.** Você precisa levá-la para fora e digitá-la de volta |
| As senhas das contas e as comunidades SNMP | **Não**, e não dá para copiá-las da tela: a caixa as mascara ao imprimir a configuração |
| As revisões de rollback | **Não**                   |
| A trilha de configuração, o spill do exportador e o histórico de sessões PPPoE | **Não**                   |
| O que já foi exportado para um coletor IPFIX | **Sim** - está fora da caixa, e a reinstalação não o alcança |
| O que já foi copiado para um syslog remoto | **Sim**, pelo mesmo motivo |

As duas últimas linhas são a razão da ordem dos passos abaixo: o que sobrevive é exatamente o que já estava fora da caixa antes de alguém digitar `yes`.

```mermaid
flowchart TD
    V["1 · anotar a versão atual"] --> T{"o pacote de atualização<br/>aceita esta caixa?"}
    T -->|sim| U["rodar o pacote.<br/><i>o disco não é tocado</i>"]
    U --> W["escolher o horário e<br/>reiniciar o dataplane"]
    T -->|não| C["2 · tirar a configuração da caixa"]
    C --> R["3 · conferir que os registros<br/>já estão fora"]
    R --> Q{"registros e trilha<br/>estão fora?"}
    Q -->|não| STOP["parar.<br/>nada aqui se reconstrói depois"]
    Q -->|sim| I["4 · instalar pela mídia nova<br/><i>o disco é apagado</i>"]
    I --> P["5 · digitar a configuração de volta,<br/>commit, save"]
    P --> S["6 · definir de novo senhas<br/>e comunidades SNMP"]
```

## 2. Leve a configuração para fora da caixa

```
prisma> show running-config
```

É o que está em vigor neste instante. Copie a saída inteira para fora da sessão: ela é escrita para ser digitada de volta no prompt, uma linha por vez, e é o único formato de exportação que existe.


:::warning
**Senhas e comunidades SNMP saem mascaradas.** A caixa não imprime hash de senha nem comunidade SNMP na tela, de propósito: um hash que aparece numa tela compartilhada durante um incidente é um hash que saiu da empresa.

A consequência é que a cópia que você levou **não restaura acesso nenhum**. Depois da reinstalação as contas e as comunidades são definidas de novo, à mão. Decida quais vão ser **antes** da janela.

:::

## 3. Confira que os registros já estão fora da caixa

**Modo BPA.** Os eventos de alocação vão para o coletor IPFIX enquanto a caixa trabalha, e o que já chegou ao coletor não é afetado. O que morre é o que existe só no volume da caixa. Se a exportação estiver parada ou atrasada, o buraco entre o coletor e a caixa é o que você vai perder.

**Modo determinístico.** Não há alocação para exportar: a prova é o algoritmo mais a configuração que estava em vigor, e é a trilha que diz qual era. Confira a trilha e compare o resumo do topo com a cópia no seu syslog remoto:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

Se não houver cópia remota da trilha, **pare aqui**. Ela não se reconstrói depois.

## 4. Instale a partir da mídia nova

O procedimento é o de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) e não muda. Três pontos que são diferentes quando a máquina não é nova:

* **O disco alvo é o mesmo de antes**, com tudo que está nele, e a confirmação com a palavra `yes` apaga o disco inteiro.
* **A pergunta sobre quantos gigabytes ficam com o volume de log volta a ser feita.** Responda pelo menos o mesmo número de antes: responder menos deixa menos espaço para a trilha, para o transbordo do exportador e, numa caixa que é o BNG, para o histórico de sessões PPPoE, sem que nada avise.
* **Se a caixa tinha espelho de registros em dois discos**, o segundo disco é perguntado de novo e apagado pelo mesmo `yes`.

## 5. Digite a configuração de volta

Entre com a senha definida durante a instalação e digite, em modo de configuração, a configuração que você levou no passo 2.

`commit` faz valer agora; `save` faz sobreviver ao próximo boot. São coisas diferentes e as duas são necessárias: uma caixa que recebeu a configuração e não salvou volta vazia no primeiro reboot.


:::warning
**Mudança remota vai com** `**commit confirmed**`**.** Uma caixa recém-instalada é uma caixa em que ninguém conferiu ainda qual interface é qual, e é exatamente onde um endereço no lugar errado corta o próprio acesso de quem está digitando.

:::

## 6. Defina de novo o que saiu mascarado

As contas e suas senhas, e as comunidades SNMP. Nada disso veio na cópia do passo 2, e uma caixa que roteia sem que a sua NMS a enxergue é uma caixa que ninguém vai perceber ficando doente.

# Ver também

* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — a página que reúne este assunto
