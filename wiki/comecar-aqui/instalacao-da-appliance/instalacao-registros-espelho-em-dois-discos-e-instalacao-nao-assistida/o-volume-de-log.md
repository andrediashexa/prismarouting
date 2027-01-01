# O volume de log

Esta página explica como o instalador divide o disco, o que fica no volume de log e como escolher o tamanho dele.

# As três partições

O disco é dividido em **três** partições, não duas:

| Partição | Conteúdo |
|----------|----------|
| ESP      | 512 MB   |
| raiz     | O resto, menos os registros |
| `/var/log/prisma-routing` | O que o operador pediu |

# O que fica no volume de log

**Esta caixa não guarda registros de conexão.** Ela os **exporta**, por IPFIX (o formato padrão de log de fluxo) via UDP ou TCP, ou por syslog, e não fica com nenhum. Quem guarda pelo ano que o Marco Civil exige é o coletor (o servidor que recebe os registros).

O que fica neste volume:

* a **trilha de configuração**, que é pequena e é a prova datada do que a caixa foi configurada para fazer;
* o **spill**: o que o exportador escreve enquanto o coletor está inalcançável.

Se os dois ficassem na raiz, dividiriam espaço com tudo que a caixa precisa para funcionar. Um coletor inalcançável por uma semana pararia a caixa de escrever a própria configuração. Com sistema de arquivos próprio, um volume de log cheio é só um volume de log cheio.

# Como escolher o tamanho

O padrão é conta, não chute. O instalador mostra:

```
  The configuration trail and the export spill go on their own
  filesystem, so that a full log cannot stop the box working. This box
  does not keep connection records: it exports them, and whoever keeps
  them for the year the law asks for is the collector. What this size
  buys is how long the box can spill while a collector is unreachable.
  The arithmetic is in
  /usr/share/doc/prisma-routing/logging.md once this box is installed.
  This disk is 240 GB; at most 231 GB can go to this volume.
Gigabytes for the trail and the export spill [30]:
```

O tamanho compra quanto tempo a caixa aguenta com o coletor fora do ar:

* O teto do *spill* é este volume, menos o maior entre 1 GB e um décimo, reservado para a trilha.
* 30 GB dão cerca de 267 dias de coletor fora do ar no IPFIX sobre TCP a 200 mil assinantes em modo dinâmico (cerca de 106 MB/dia nesse fio), ou cerca de 53 dias no syslog.
* Com os dois ligados, metade para cada.
* **Modo determinístico exporta quase nada** e precisa de quase nada disso. Por isso é uma pergunta e não uma constante.
* A raiz nunca fica com menos de 8 GB. Um tamanho que a deixaria é recusado com a conta, em vez de aceito e descoberto depois.


:::info
O volume é montado com `nofail`. Uma caixa que não sobe porque esse volume sumiu é uma caixa em que ninguém consegue entrar para descobrir por quê: ela sobe e reclama. Por isso o autoteste de boot **informa onde o volume está**. Sem isso, uma caixa cujo volume não montou voltaria a escrever na raiz em silêncio.

:::

# Próximo passo

[Espelho do volume de log em dois discos](/s/wiki/doc/espelho-do-volume-de-log-em-dois-discos-VibDzAeqG6)
