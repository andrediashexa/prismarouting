# Pool: a reserva de um pool determinístico

Esta página explica o `reserve`: os únicos blocos extras que um pool determinístico tem para dar a quem encher o seu. Leia antes de escolher o número, porque ele reduz a capacidade do pool.


:::info
**Em poucas palavras:** num pool determinístico a fórmula entrega todos os blocos, e quem enche o seu é derrubado. `reserve <n>` guarda `n` blocos de cada endereço público fora da fórmula para servir de extra. O preço é atender menos assinantes.

:::

# O problema

Num pool `mode deterministic` **não existe bloco sobrando**: a fórmula entrega todos os blocos a algum assinante. Quem enche o seu bloco é derrubado — a internet do cliente para, com a caixa saudável. Qualquer bloco entregue como extra seria o bloco de outra pessoa, e o mapeamento dela quebraria em silêncio.

`reserve <n>` guarda **n blocos de cada endereço público** fora da fórmula. São esses, e só esses, os blocos que um pool determinístico tem para dar.

# Exemplo

```
reserve 1
```

A conta muda junto, e é o preço:

```
blocos por endereço      = portas por endereço / block-size
blocos que a fórmula usa = blocos por endereço - reserve
capacidade               = endereços públicos x blocos que a fórmula usa
```

`show cgnat pool` mostra as duas contas lado a lado, e a capacidade já vem descontada:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

`reserve` é campo de mapeamento: mudar ou tirar a reserva reconstrói o pool e remapeia assinantes.

# O que é registrado

Cada bloco entregue da reserva vira **um registro próprio** no log de blocos, e a devolução dele também. É a única coisa que o modo determinístico registra por assinante, e tem de ser: é o único bloco que a fórmula não produz, então a configuração datada não responde por ele sozinha.

# Como acompanhar

`show cgnat blocks` mostra a reserva e conta as recusas:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

Essa contagem é **separada** de um assinante bater no `max-blocks`, porque a ação é outra:

| O que aconteceu | O que fazer |
|-----------------|-------------|
| a reserva acabou (`reserve exhausted`) | aumentar a reserva ou acrescentar endereços públicos |
| o assinante bateu no `max-blocks` | aumentar o limite por assinante |

# Três coisas antes de escolher o número

* **Uma reserva menor que o número de workers deixa workers sem nada.** A caixa avisa na criação do pool e cria o pool assim mesmo. Recusar faria um pool aceito hoje não subir depois de a máquina ganhar workers, o que derruba todo mundo.
* **A caixa prefere um bloco do próprio endereço público do assinante**, para que quem está do outro lado continue vendo um host só. É preferência, não garantia: se não houver um livre na fatia daquele worker, ela entrega outro em vez de recusar.
* `**reserve**` **não vale em** `**mode bpa**` e é recusado lá. Um pool dinâmico já tem blocos sobrando — a lista de livres é exatamente de onde sai o bloco extra —, então uma reserva tiraria blocos da própria lista de onde eles vêm.

# Próximo passo

* [Pool: onde ficam os blocos extras (`block-stride`)](/s/wiki/doc/pool-onde-ficam-os-blocos-extras-block-stride-FBqejXMZBe)
