# Regras: arquivos que não são da versão informada

Esta página explica o `[FAIL]` do autoteste que diz que arquivos da caixa não são da versão que ela informa, e o que fazer.

# O que o autoteste confere

A primeira linha do autoteste, e a resposta de `show version`, é a versão da caixa. Essa linha é uma frase única sobre cerca de trinta arquivos: o interpretador de comandos, o plugin do plano de dados, os utilitários, as unidades de serviço e os documentos instalados.

Quando a instalação termina, ela deixa ao lado da versão a lista do que colocou na caixa, com uma **soma de verificação** (uma "impressão digital" do conteúdo) para cada arquivo. A cada boot, o autoteste refaz essas somas e compara.

Com tudo em ordem, é uma linha só:

```
  [ ok ] all 31 files of that build are the ones it shipped
```

Quando algum arquivo não confere, o autoteste diz quais:

```
  [FAIL] 1 file(s) on this box are not from 0.72.0 (beefcaf):
          usr/bin/prisma-routing-tune
```

# Por que acontece, e por que importa

Acontece de três maneiras, todas comuns:

* alguém copiou um arquivo de outra versão para a caixa (em geral para provar uma correção, e depois ele ficou);
* uma instalação parou no meio;
* uma atualização passou por parte da caixa e não pelo resto.

Em qualquer dos três casos, a caixa continua funcionando e encaminhando. É por isso que a linha importa: sem ela, a versão informada segue sendo lida como verdade, e todo diagnóstico a partir dali é feito contra as notas de outra versão.

# O conserto

Instale de novo, inteira, a versão que a caixa informa. [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) descreve o procedimento e o que ele custa.

Se foi você quem colocou o arquivo ali de propósito, essa linha é a caixa lembrando que ele continua lá.


:::info
**Os três arquivos de configuração nunca aparecem nessa lista.** `tune.env`, `vpp-base.conf` e `prisma-routing.conf` são escritos uma única vez, na primeira instalação, e a partir daí são seus: nem a atualização os substitui, nem o autoteste opina sobre o conteúdo deles. Editar o `tune.env` é o arquivo cumprindo a função dele, não um defeito.

:::

# Linhas vizinhas, que não acusam a caixa

| Linha | O que quer dizer |
|-------|------------------|
| `[warn] no /usr/share/prisma-routing/MANIFEST, so nothing checked that line` | a lista não está lá. Toda instalação deixa uma, então ou ela foi apagada, ou a instalação não chegou ao fim. Nada foi medido, o que é diferente de nada estar errado |
| `[warn] /usr/share/prisma-routing/MANIFEST names no files, so it checked nothing` | a lista está lá e está vazia. Mesma leitura: nada foi comparado |

# Como saber se deu certo

No boot seguinte à reinstalação, o autoteste mostra `[ ok ] all 31 files of that build are the ones it shipped` (o número de arquivos é o da sua versão).

# Ver também

* [Regras que evitam incidente](/s/wiki/doc/regras-que-evitam-incidente-YxrR19JB5y)
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt)
