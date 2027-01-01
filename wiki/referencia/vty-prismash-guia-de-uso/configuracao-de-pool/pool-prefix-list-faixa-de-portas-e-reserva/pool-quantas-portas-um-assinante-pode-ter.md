# Pool: quantas portas um assinante pode ter

Esta página mostra como `block-size`, `max-blocks` e `initial-allocation` definem quantas portas cada assinante recebe e até quanto ele pode crescer. Com isso um pool atende um medidor inteligente e uma casa pesada ao mesmo tempo.


:::info
**Em poucas palavras:** o assinante começa com um bloco e ganha outro cada vez que enche os que tem, até o `max-blocks`. Num pool BPA, `initial-allocation` faz ele começar com mais de um bloco. Bloco pequeno custa mais registros no log.

:::

# Exemplo: começar pequeno e crescer

`block-size` e `max-blocks` juntos **já são uma faixa**:

```
block-size 64
max-blocks 8
```

* Um assinante **começa com 64 portas**.
* Só recebe um segundo bloco quando enche o primeiro, e só então um terceiro — até 8 blocos, 512 portas.
* O medidor nunca pede o segundo e custa 64 portas ao pool. A casa pesada chega às 512 sozinha, sem ninguém configurar nada para ela.

`show cgnat pool` mostra a faixa em portas, que é a unidade em que se vende:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

# Uma primeira alocação maior que o degrau

Num pool `mode bpa`, a primeira alocação pode ser maior que o degrau em que o assinante cresce. Para começar com 512 portas e crescer de 256 em 256, até 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```


1. O bloco é de 256 portas, e é esse o degrau.
2. `initial-allocation 512` faz o assinante novo receber **dois** blocos já no primeiro pacote.
3. Dali em diante ele ganha um bloco de 256 cada vez que enche os que tem, até os 10 blocos do `max-blocks`.

`show cgnat pool` mostra a faixa a partir da primeira alocação:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

## O que o `commit` recusa em `initial-allocation`

Em nenhum destes casos o número faria o que diz:

* **portas que não fecham um número inteiro de blocos** (`initial-allocation 300` com `block-size 256`);
* **mais do que o** `**max-blocks**` **permite** (`initial-allocation 4096` com 10 blocos de 256);
* **um pool** `**mode deterministic**`, em que o primeiro bloco do assinante é o da fórmula.

## Como ela se comporta

* Cada bloco da primeira alocação vira um registro próprio no log de blocos, exatamente como se tivesse sido entregue um de cada vez.
* Mudar `initial-allocation` vale para os **próximos** assinantes novos e não mexe em quem já tem blocos. Por isso é aplicado no lugar, sem derrubar sessão.
* Um assinante que fica sem sessão nenhuma e volta antes de o bloco dele ser liberado recebe de volta o mesmo primeiro bloco, e cresce dali pelos degraus normais. A primeira alocação completa é para quem chega sem bloco nenhum.

# O custo de um bloco pequeno: volume de registro

Cada bloco entregue a um assinante vira um registro próprio no log de blocos. Uma casa que chega a 8 blocos gera 8 registros; com `block-size 512` e um bloco só, gera 1.

Escolha o menor bloco que ainda deixe a maioria dos assinantes dentro de **um** bloco, e use `max-blocks` para a minoria que precisa de mais.

# Próximo passo

* [Pool: a reserva de um pool determinístico](/s/wiki/doc/pool-a-reserva-de-um-pool-deterministico-CKZn0XOCHE)
