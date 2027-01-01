# show system load: quanto falta para o limite

Esta página mostra como medir quão carregado está o encaminhamento e quanto a caixa ainda aguenta. Use antes de pôr mais assinantes numa caixa ou quando suspeitar que ela está no limite.


:::info
**Em poucas palavras:** o uso de CPU não diz nada, porque um worker do VPP lê 100% mesmo parado. `show system load` mede o que cada worker faz a cada volta (`vectors/call` e `busy`). O limite da caixa é o do worker **mais ocupado**, não a soma. O comando não zera nenhum contador.

:::

# Por que não olhar a CPU

Um **worker** é uma thread do dataplane que encaminha pacotes. Ele fica em *polling* (perguntando à placa o tempo todo se chegou pacote) e lê 100% de CPU mesmo parado.

O que diz quanto falta para o limite é o que ele faz a cada volta:

* quantos pacotes leva por chamada (`vectors/call`): perto de 1 parado, e até 256 no limite;
* que fração do seu tempo vai para o grafo de encaminhamento (`busy`).

O limite da caixa é o do worker **mais ocupado**, não a soma: o CGNAT prende cada assinante ao worker que é dono do seu bloco.

# Exemplo

```
prisma> show system load seconds 10
forwarding load, measured over 10.0 s (no counter cleared)
  worker      pps in  vectors/call     loops/s    busy
  0               29          1.62     2223474    0.1%
  1              290          1.36     2252894    0.4%
  busiest: worker 1, 0.4% busy, 290 pps in
  headroom: not estimated, the busiest worker is under 5% busy
    at this load a packet costs far more than it does under load, so
    pps over busy would mean nothing; the ceiling is measured on the bench
  bench reference: one worker flat out, graph only (lab/ceiling.sh), does
    808 at 1500 B, 1100 at 512 B, 1513 at 64 B, in kpps. The same run in the
    first production VM (hyperthreads, a busy host) gave 130 to 190 at
    1500 B: plan with that figure, not the bench's
buffers  20667 of 430184 in use (4.8%)
```

# Como ler

| Linha ou coluna | O que significa |
|-----------------|-----------------|
| `seconds <1-60>` | A janela da medida; 5 por padrão |
| `pps in`        | Pacotes por segundo que entram naquele worker |
| `vectors/call`  | Pacotes por chamada: perto de 1 parado, até 256 no limite |
| `loops/s`       | Voltas por segundo do worker |
| `busy`          | A fração de ocupação: o tempo que vai para o grafo de encaminhamento |
| `busiest`       | O worker mais ocupado, que é o limite da caixa |
| `headroom`      | O **piso** do que o worker mais ocupado ainda carrega (pps sobre ocupação). Abaixo de 5% de ocupação, não é estimado |
| `bench reference` | Quanto um worker encaminha a toda velocidade, medido no laboratório |
| `buffers`       | O uso do pool de buffers |

A tela também mostra as perdas das placas na janela (`rx-miss`, `rx-no-buf`, `tx-error`).

**O normal:** `busy` baixo, `vectors/call` perto de 1, perdas zeradas.

**O que indica que a caixa está chegando ao limite:** `busy` alto no worker mais ocupado, `vectors/call` subindo em direção a 256, e perdas nas placas.

## Por que o `headroom` às vezes não é estimado

Com pouco tráfego a caixa **não estima**. Com um pacote por chamada, cada pacote custa de 10 a 50 vezes o que custa sob carga, e o quociente não significaria nada.

Acima de 5%, o número que aparece é um **piso**: o custo por pacote cai com a carga, então o worker carrega mais que isso. O teto de verdade se mede no laboratório, e não se lê do tráfego ao vivo.

## A referência da bancada

Abaixo do bloco, a **referência da bancada** diz quanto um worker encaminha a toda velocidade, só pelo grafo do CGNAT, por tamanho de quadro. É a medida de uma CPU de laboratório.


:::warning
Medida dentro da primeira VM de produção, a mesma prova deu de 130 a 190 mil pacotes por segundo por worker a 1500 bytes: de quatro a seis vezes menos. **O número para planejar é o da VM, não o da bancada.**

:::

# Ver também

* [Os demais show: sistema e versões](/s/wiki/doc/os-demais-show-sistema-e-versoes-jeSrKoDPdv) — `show system cpu cores` e `show system tuning advice`
* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
