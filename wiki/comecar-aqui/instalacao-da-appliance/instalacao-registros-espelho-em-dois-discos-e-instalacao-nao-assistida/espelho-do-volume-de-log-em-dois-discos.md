# Espelho do volume de log em dois discos

Esta página explica o espelho do volume de log num segundo disco: por que ele existe, o que ele protege e como acompanhar o estado dele.


:::info
**Em poucas palavras:** só o volume de log é espelhado, não o sistema. Se um disco morre, os registros continuam no outro. O padrão é não espelhar.

:::

# Por que espelhar

Com um disco só, uma única falha de hardware perde **o que está nesse volume**. Isso não é a mesma coisa que ficar fora do ar: indisponibilidade acaba com uma reinstalação, e essa perda não acaba.

* A trilha de configuração é a prova datada do que a caixa foi configurada para fazer. Em modo determinístico, ela é metade da resposta a uma ordem judicial; o algoritmo é a outra metade.
* O spill são registros que o coletor **ainda não recebeu**. Um disco que os leva abre um buraco no ano de guarda de outra pessoa, e nada nesta caixa recompõe isso.

# A pergunta do instalador

Quando a máquina tem um segundo disco, o instalador pergunta:

```
  This machine has another disk. The log volume - the configuration
  trail, and the records the collector has not received yet - can be
  kept on BOTH, so that one disk failing does not take it with it,
  which is a loss no reinstall undoes.
  The system is NOT mirrored: a dead system disk is a reinstall, and
  what is on the survivor can still be read on another machine.
  EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED.
  a) /dev/sdc         932G  WD Black 1TB
  none) one disk, no mirror   <- default

Mirror the log volume onto which disk [none]:
```


:::warning
**O padrão é** `**none**`**, e Enter vazio aceita o padrão.** Um segundo disco dentro da máquina não é autorização para destruir o que há nele. A confirmação final repete **os dois** discos, porque os dois são apagados pelo mesmo `yes`.

:::

O segundo disco é recusado quando:

* é o disco alvo;
* é a mídia de boot;
* é uma partição em vez de um disco inteiro;
* é menor que o tamanho pedido para o volume de log (um espelho tem o tamanho do menor disco dele).

Uma caixa com **um disco só** não é perguntada, não ganha arranjo nenhum e o autoteste dela não fala em espelho. Nada muda para quem tem um disco.

# Por que o volume, e não o sistema

A assimetria é a razão de existir do espelho. Os dois lados foram medidos numa caixa instalada e depois ligada com um dos discos fora:

| Morre o disco | O que foi observado |
|---------------|---------------------|
| Do espelho    | A caixa sobe normalmente. O volume continua montado no arranjo rodando com uma perna só, o que foi gravado antes da falha continua lá, e o autoteste diz `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` sem ninguém logado |
| Do sistema    | A máquina não chega a carregar nada: fica no firmware. É reinstalação. **O conteúdo do disco sobrevivente foi lido em outra máquina**, com aquela caixa desligada |

# O que o autoteste diz depois

O autoteste de boot informa o estado do espelho em **todo** boot. Um espelho que ninguém acompanha vira, em silêncio, um disco só, e depois nenhum.

| Linha no autoteste | Significado |
|--------------------|-------------|
| `[ ok ] records mirrored on 2 disks (...)` | Os dois discos, em dia |
| `[ ok ] ... synchronising 20.0%` | Os dois discos, ainda copiando. Já está protegido |
| `[warn] the records mirror is REBUILDING` | Disco trocado, cópia em andamento |
| `[FAIL] the records mirror is DEGRADED` | **Um disco morreu.** A próxima falha perde o ano |
| `[FAIL] ... installed with a records mirror and is not using it` | A caixa foi instalada com espelho e não está usando nenhum |

Logo depois da instalação o espelho ainda está sincronizando, em segundo plano. A caixa já pode ser usada: a gravação vai para os dois discos desde o primeiro instante.

# Como saber se deu certo

O autoteste mostra `[ ok ] records mirrored on 2 disks (...)` ou, logo depois da instalação, `[ ok ] ... synchronising`.

# Próximo passo

[Instalação não assistida](/s/wiki/doc/instalacao-nao-assistida-425fawXQim)
