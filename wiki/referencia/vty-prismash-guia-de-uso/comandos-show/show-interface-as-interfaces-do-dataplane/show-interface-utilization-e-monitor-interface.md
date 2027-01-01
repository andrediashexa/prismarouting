# show interface utilization e monitor interface

Esta página mostra como saber quanto está passando numa porta **agora**, numa amostra de alguns segundos ou ao vivo. Use quando a pergunta é "o enlace está cheio?".


:::info
**Em poucas palavras:** `show interface` mostra contadores, que são totais desde o boot. `show interface utilization` faz várias leituras, divide pelo tempo e mostra a taxa em bit/s, com um pequeno gráfico. `monitor interface` faz o mesmo ao vivo, redesenhado a cada segundo até `q`.

:::

# `show interface utilization`: quanto está passando agora

```
show interface utilization [<nome>] [interval <segundos>] [count <n>]
```

Para saber a taxa são necessárias duas leituras e a divisão pelo tempo entre elas. Por isso este comando **demora**, e diz de quanto é a demora antes de começar:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  enp1s0                       8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  enp2s0                     675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    enp1s0                     0.8% of 1.00 Gbit/s
    enp2s0                    12.4% of 10.00 Gbit/s
```

| Argumento | Efeito |
|-----------|--------|
| `<nome>`  | Só as interfaces cujo nome começa assim |
| `interval <segundos>` | Tempo entre amostras; padrão 2, entre 0,1 e 60 |
| `count <n>` | Quantas amostras; padrão 5, entre 1 e 120 |

## Como ler

| Parte | O que significa |
|-------|-----------------|
| `rx`, `tx` | A taxa recebida e enviada, em bit/s, no múltiplo em que um operador diria o número |
| `rx history`, `tx history` | Uma barra por amostra |
| `bars are each interface's share of its own line rate` | As barras são a fatia da taxa de linha, e a porcentagem embaixo é real |

* **O tempo decorrido é medido, não suposto.** Numa caixa carregada (a única em que a pergunta interessa), dois segundos de espera não são dois segundos, e uma taxa calculada pelo intervalo nominal estaria errada exatamente ali.
* **Quando o dataplane informa a velocidade do enlace**, a barra é a fatia daquela interface da própria taxa de linha, e a porcentagem é real.
* **Quando não informa** (interface virtual, por exemplo), a barra é escalada para a maior amostra daquela execução, e a caixa **diz isso**, em vez de apresentar porcentagem de uma capacidade que não conhece.
* Tráfego que arredondaria para nada é desenhado no nível mais baixo, não no traço de base: *um fio de tráfego* e *silêncio* são respostas diferentes.
* `Ctrl-C` encerra antes do fim, e o gráfico sai com o que já foi amostrado. Interrompido antes da segunda leitura, não há taxa a mostrar, e a caixa diz isso em vez de imprimir zeros.
* Pacotes descartados durante a amostragem, e um contador que andou para trás porque alguém limpou as interfaces no meio, são reportados no fim.

# `monitor interface`: o mesmo, ao vivo

```
monitor interface [<nome>...] [interval <segundos>]
```

`show interface utilization` responde por alguns segundos e termina. `monitor interface` é a tela que **fica**: redesenhada no lugar a cada amostra até `q` ou `Ctrl-C`, com um gráfico por interface para cada sentido. Esta é a tela de uma porta recebendo um fluxo de 800 kbit/s:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

| Argumento | Efeito |
|-----------|--------|
| `<nome>`  | Essa interface. Uma palavra que não é o nome de nenhuma vale para todas que começam assim. Sem nome, todas menos `local0` |
| `interval <segundos>` | Tempo entre amostras; padrão 1, entre 0,5 e 60 |

| Tecla | Efeito |
|-------|--------|
| `q` ou `Ctrl-C` | Sai, e devolve o terminal exatamente como estava |
| `l`   | Troca a escala de todos os gráficos entre a própria e a taxa de linha |
| `n`, espaço, seta para a direita ou para baixo, Page Down | Próxima página |
| `p`, `b`, seta para a esquerda ou para cima, Page Up | Página anterior |

## Como ler a tela

* **A escala está sempre escrita.** Por padrão cada interface usa a própria, arredondada para 1, 2 ou 5 vezes uma potência de dez. Assim um fio de 10 Mbit/s numa porta de 10G aparece.
* Com `l`, o gráfico passa a ser a fatia da taxa de linha, e o título diz, por exemplo, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. Uma interface cuja velocidade o dataplane não informa diz `no line rate known` e fica na própria escala.
* **Ao lado de cada gráfico:** a taxa mais recente em bit/s e em pacotes por segundo, e os erros e descartes somados sobre as amostras da tela. Antes da segunda leitura não há taxa, e a coluna diz `--`, nunca 0.
* **A janela anda:** tantas amostras quanto o terminal tem de largura, a mais nova à direita. Interfaces que não cabem na altura vão para as páginas seguintes, nunca são cortadas.
* Cabe num console serial de 80 colunas, e num console que responde em ASCII o gráfico é desenhado em ASCII.
* **Mesma amostragem de** `show interface utilization`, então os dois não discordam de uma taxa.
* Se o dataplane parar de responder, a tela não fecha: o gráfico segura a última amostra, e a linha de baixo diz desde quando.

**Para ir além:** quando `errors` ou `drops` crescem, `show interface drops` diz de que são feitos os descartes (muitos são esperados numa caixa em serviço), e `show interface <nome> transceiver` mostra a óptica.

## Limites

* **Não é para script.** Em `prismash -c`, num pipe ou num arquivo, o comando se recusa e indica `show interface utilization`, sem escrever nenhuma sequência de controle.
* **O custo foi medido antes do padrão de 1 segundo:** com 201 interfaces e tráfego, cada leitura levou 4 ms e ocupou 2,2 ms da thread principal do VPP, menos de 1% de um núcleo a uma leitura por segundo.

# Ver também

* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a visão geral
* [show interface drops: por que a interface descartou](/s/wiki/doc/show-interface-drops-por-que-a-interface-descartou-iZlaxhBSnv)
