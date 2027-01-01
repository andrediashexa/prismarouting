# show interface drops: por que a interface descartou

Esta página mostra de que é feito o contador de descartes de cada interface. Use quando `show interface` mostra descartes e você precisa saber se são normais ou um problema.


:::info
**Em poucas palavras:** `show interface drops` lista, para cada interface que descartou algo, os motivos que somam o contador. Cada motivo vem marcado `expected` (normal numa caixa em serviço) ou `look` (descubra quem provoca). O que nenhum contador explica aparece numa última linha, separada.

:::

`show interface` mostra quantos pacotes uma interface descartou, e `show cgnat drops` explica o que o CGNAT descartou. Nenhuma das duas diz **de que é feito** o contador de descartes de uma interface. Esta diz.

# Exemplo

```
show interface drops
```

```
prisma> show interface drops
  ens16.3002
      dropped 856016 of 45753584 received (1.9%)
          689458  aimed at a block nobody holds                     expected
          161137  aimed at a port in no block                       expected
            3910  a reply with no session                           expected
            1016  GRE that is not PPTP's                            expected
             395  a protocol the CGNAT does not translate           expected
              67  malformed: cut short                              look
              33  not explained by any counter read
```

# Como ler

* A primeira linha de cada interface dá o total descartado, sobre o total recebido, e a porcentagem.
* Cada linha seguinte é um motivo: quantos pacotes, o que eram, e a marca.
* **A última linha de cada interface é um número.** Um motivo só é atribuído a uma interface quando os contadores bastam para dizer qual. O que nenhum contador lido explica aparece em `not explained by any counter read`, e a tela nunca afirma que tudo está explicado quando não está.

| Marca | Quer dizer | Exemplos |
|-------|------------|----------|
| `expected` | O que uma caixa em serviço conta | Uma varredura da internet em um bloco que ninguém tem; LLDP numa porta onde ele está desligado |
| `look` | Um contador que, quando cresce, pede que você descubra quem o provoca | Quadros MPLS que chegam a uma caixa que não roteia MPLS |

# Detalhes da conta

* **O contador de uma porta física inclui o das suas subinterfaces.** Por isso a tela tira o das subinterfaces antes de comparar a porta com os motivos dela.
* Os contadores do dataplane são somados entre todos os workers. Os motivos que não cabem a uma só interface aparecem à parte, em `not tied to one interface`.
* A tela lê contadores: não captura pacotes, e custa poucas consultas ao dataplane numa caixa que está carregando assinantes.

# Ver também

* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a visão geral
* [show cgnat: as perguntas do CGNAT](/s/wiki/doc/show-cgnat-as-perguntas-do-cgnat-k91qbh2XA2) — `show cgnat drops`, o que o CGNAT descartou
