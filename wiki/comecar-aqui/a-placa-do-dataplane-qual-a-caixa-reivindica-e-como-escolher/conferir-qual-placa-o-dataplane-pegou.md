# Conferir qual placa o dataplane pegou

Esta página mostra como ver quais placas o dataplane reivindicou e por quê. Um único comando responde.

```
show hardware
```

Além de listar as placas, a tela explica a decisão. A caixa diz as duas metades: o que pegou e o que deixou. Uma caixa que pegasse uma placa em silêncio seria pior do que uma que pergunta. E uma que poupasse uma em silêncio deixaria você sem explicação para uma placa ausente.

# O que aparece em cada tipo de caixa

**Caixa de uma placa só, instalada com essa placa como rede de gerência:**

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

**Caixa instalada sem rede de gerência** (`none`, o padrão): a frase diz que o dataplane fica com todas e que nenhuma placa está reservada para o Linux. Então a caixa é alcançada pelo console.

**Caixa com várias placas e uma reservada na instalação:** a tela conta as placas (`The dataplane claims 2 of this box's 3 cards`). Depois lista as reivindicadas sob `Claimed by the dataplane:` e a reservada sob

```
Reserved for Linux:
```

seguida do nome da placa e da frase que diz que ela é a rede de gerência com que a caixa foi instalada.

# O nome das placas

O nome é sempre o que o Linux deu à placa (`enp4s0`, `enp2s0`). A caixa mantém esse nome também para as placas que o dataplane reivindica. É com ele que elas aparecem em `show interface` e no prompt `[edit interface enp4s0]`.


:::info
O autoteste de boot diz a mesma coisa no console. Serve para quem está olhando a tela e ainda não digitou nada.

:::

# Próximo passo

* [Escolher a placa do dataplane](/s/wiki/doc/escolher-a-placa-do-dataplane-UwsplEYSI1), se a escolha automática não serve para você
* Volte para [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz)
