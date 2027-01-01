# Começar pequeno e crescer só quem precisa

Esta página mostra como um pool dinâmico atende, ao mesmo tempo, um aparelho que usa poucas portas e uma casa que usa muitas, sem desperdiçar portas.


:::info
**Em poucas palavras:** `block-size` e `max-blocks` juntos formam uma **faixa de portas por assinante**. Quem usa pouco fica com um bloco pequeno; quem usa muito ganha blocos, um de cada vez. O custo é mais registros no log.

:::

# A faixa de portas por assinante

```
configure
 nat
  cgnat
   pool residencial
    block-size 64
    max-blocks 8
    exit
   exit
  exit
 commit
```

Com isso:

* um medidor inteligente fica com **64 portas** e nunca pede o segundo bloco;
* uma casa pesada chega às 512 sozinha, um bloco de cada vez, à medida que enche cada um, sem ninguém configurar nada para ela.

Com um bloco único de 512 portas, o medidor custaria ao pool as mesmas 512.

`show cgnat pool` mostra a faixa em portas:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```


:::warning
`block-size` **reconstrói o pool** e derruba todas as sessões dele. `max-blocks` não. Mudar os dois de uma vez é uma mudança de mapeamento, e o `commit` recusa até que ela seja pedida pelo nome.

:::

# Uma primeira alocação maior

Se todo assinante novo precisa de mais de um bloco logo de início, `initial-allocation <portas>` entrega de uma vez uma primeira alocação maior. Depois, o crescimento segue um bloco de cada vez a partir dela.

Exemplo: "primeiro 512, depois de 256 em 256" é `block-size 256`, `max-blocks 10` e `initial-allocation 512`.

Regras do `initial-allocation`:

* o valor precisa ser um número inteiro de blocos e não pode passar de `max-blocks`;
* vale só em pool **dinâmico**;
* é aplicado no lugar e muda o que o **próximo** assinante novo recebe, sem mexer em quem já tem bloco;
* cada bloco dessa primeira alocação é um `natEvent 16` próprio;
* `show cgnat pool` passa a mostrar a faixa a partir dela.

# O preço do bloco pequeno

O custo é **volume de registro**: cada bloco entregue vira um registro próprio no log. A casa que chega a oito blocos gera oito registros onde um bloco grande geraria um.

Regra prática: escolha o **menor bloco que ainda deixe a maioria dos assinantes dentro de um só**, e use `max-blocks` para a minoria.

# Como saber se deu certo

`show cgnat pool` mostra a linha `per sub` com a faixa que você queria, por exemplo `64-512 ports (1-8 blocks, ...)`.

# Próximo passo

[Onde os blocos extras caem](/s/wiki/doc/onde-os-blocos-extras-caem-wFAlv4N7BQ)
