# Autoteste: as filas de recepção

Esta página explica a linha `rx queues` do autoteste do boot. Ela diz quantas filas de recepção cada placa **realmente abriu**, e não só quantas foram pedidas.


:::info
**Em poucas palavras:** cada fila de recepção de uma placa é entregue a um **worker** (um núcleo da CPU dedicado a encaminhar pacotes). Uma placa com menos filas que workers deixa núcleos parados: a caixa encaminha, mas com uma fração do que o processador poderia fazer.

:::

# Como o pedido é feito

O ajuste de boot dimensiona os workers pelo processador e pede uma fila por worker, limitado ao que a placa informou. O autoteste lê, do dataplane em execução, quantas filas cada placa abriu, e compara com o pedido.

# As quatro formas da linha

**Tudo certo:**

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` é o que a placa abriu e o máximo que ela tem. O nome é o que o dataplane dá à placa, que é o nome que ela tinha no Linux.

**Menos filas que o pedido (aviso):**

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

Só esse número de workers recebe dessa placa, e os outros não recebem nada dela. A caixa encaminha, mas com uma fração do que o processador poderia fazer.

**Nenhuma fila aberta (falha):** o driver recusou a placa e não abriu fila nenhuma, embora o dataplane ainda liste a contagem com que ela foi configurada. O autoteste lê o estado do driver junto com a contagem e trata isso como falha:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

Essa mesma placa aparece como interface em estado `error`, algumas linhas abaixo.

**Nada pôde ser lido:** a palavra `requested` fica só para a caixa em que nada pôde ser lido. O número é o que foi **pedido**, e a linha de baixo diz que é só isso:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

Numa caixa que não entregou placa nenhuma ao dataplane, e por isso não pediu nada, a linha diz isso por extenso em vez de sair vazia:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

# Próximo passo

[Autoteste: o ajuste de boot está valendo?](/s/wiki/doc/autoteste-o-ajuste-de-boot-esta-valendo-Q1AX5w3Ro2)
