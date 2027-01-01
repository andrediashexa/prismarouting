# O arquivo de ajuste tune.env

Esta página descreve o arquivo `/etc/prisma-routing/tune.env`, que a caixa lê a cada boot para ajustar núcleos e memória, e como o self-test confere o que o kernel realmente fez.


:::info
**Em poucas palavras:** cada valor tem uma forma. Um valor errado é recusado em voz alta e a caixa usa o padrão de fábrica. Qualquer mudança só vale no boot seguinte.

:::

# O que cada variável aceita

Um valor fora da forma é **recusado em voz alta**, com o nome da variável e o valor entre aspas, e a caixa usa o padrão de fábrica no lugar.

| Variável | Aceita | De fábrica | Se for recusado |
|----------|--------|------------|-----------------|
| `PRISMA_DATAPLANE_IF` | nome de interface, ou vazio | vazio      | —               |
| `PRISMA_SUBSCRIBERS` | só dígitos | `200000`   | `200000`        |
| `PRISMA_LOW_LATENCY` | `1` ou `0`, mais nada | `1`        | `1`             |
| `PRISMA_MAX_WORKERS` | só dígitos, ou vazio para sem limite | vazio      | sem limite      |
| `PRISMA_CGNAT_MEMORY_GB` | GB inteiros, ou vazio para a estimativa por `PRISMA_SUBSCRIBERS` | vazio      | a estimativa    |
| `PRISMA_CONTROL_PLANE_CORES` | só dígitos, 1 ou mais, ou vazio | vazio (um núcleo) | um núcleo       |
| `PRISMA_MAIN_THREAD` | `shared` ou `dedicated`, ou vazio | vazio (`shared`) | `shared`        |
| `PRISMA_CGNAT_WORKERS` | só dígitos, 1 ou mais, ou vazio | vazio (todos) | todos fazem as duas coisas |
| `PRISMA_CONTROL_PLANE_MEMORY_GB` | GB inteiros, 1 ou mais, ou vazio | vazio (um quarto da RAM) | um quarto da RAM |
| `PRISMA_BUFFERS_PER_NUMA` | só dígitos, ou vazio | vazio (16384 por worker) | 16384 por worker |

## `PRISMA_LOW_LATENCY`

`PRISMA_LOW_LATENCY=1`:

* desliga os estados profundos de economia de energia do processador;
* desliga as páginas grandes transparentes;
* mantém o governador de frequência em `performance`.

Custa energia e compra rajada previsível. É por isso que vem `1`: isto é um roteador. `0` deixa os três em paz, para uma caixa que precisa economizar mais do que precisa encaminhar.


:::warning
**Escreva exatamente** `**1**` **ou** `**0**`**.** Um valor como `true` ou `sim` é recusado. A caixa diz qual variável recusou, com que valor, e quais são os dois valores que ela aceita e o que cada um faz. Ela segue com `1` e o boot continua.

Isso é deliberado: um erro de digitação **não** pode custar o ajuste da caixa. Uma configuração ignorada você conserta editando uma linha. Um boot que falha no meio do ajuste deixa a linha de comando do kernel dizendo uma coisa e o arquivo do dataplane dizendo outra, e aí a caixa encaminha pela metade sem contador nenhum para mostrar.

:::

# Só vale no boot seguinte

Isolamento de núcleos, hugepages e estados de energia são linha de comando do kernel. Quando o arquivo já diz uma coisa e a caixa ainda está rodando a linha antiga, o self-test de boot diz isso com todas as letras, em vez de dar a caixa por ajustada.

# O self-test lê o que o kernel fez, não o que foi pedido

Um parâmetro pode se perder em três lugares:

* o `update-grub` não rodou;
* a caixa não reiniciou;
* o kernel viu e recusou.

Uma caixa que pediu páginas de 1 GB num processador que não tem página de 1 GB ficou a vida inteira dizendo que estava ajustada. Por isso são dezesseis regras lidas de volta da máquina em funcionamento, cada uma em um de quatro estados:

* **valendo**
* **pedido e não valendo**
* **não dá para ler nesta caixa**
* **não foi pedido aqui**

Os quatro estão descritos, com as linhas que a caixa imprime, em [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt).

## Os núcleos que o dataplane recebeu

O equipamento calcula o plano de núcleos a cada boot e o grava em um arquivo que o dataplane lê ao iniciar. Duas coisas podem sair do lugar sem nenhum sintoma:

* o dataplane pode estar rodando desde **antes** da última mudança de plano. Nesse caso ele continua nos núcleos com que subiu, enquanto a tela reporta o plano novo;
* a linha de comando do kernel pode não ter acompanhado. Nesse caso uma thread de encaminhamento divide o núcleo com todo o resto.

Nos dois casos a caixa dá boot, encaminha, responde a tudo e entrega uma fração da capacidade. **Não há contador que denuncie isso**: uma thread que nunca dorme marca 100% de uso tendo ou não o núcleo só para ela.

Por isso o self-test não confere o arquivo. Ele confere onde o kernel realmente colocou as threads do dataplane e quais núcleos o kernel realmente está isolando, e reclama quando os três não concordam.

| Caso | O que resolve |
|------|---------------|
| Dataplane rodando desde antes da mudança | Reiniciar o dataplane |
| Linha de comando do kernel não acompanhou | Um `update-grub` e um reboot |

# Próximo passo

[Memória do CGNAT: como a caixa calcula](/s/wiki/doc/memoria-do-cgnat-como-a-caixa-calcula-6c6JQMlDFz)
