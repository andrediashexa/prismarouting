# Quantos estão perto do limite: o histograma e o alarme

`show cgnat top` responde **quem** está perto do limite. Esta página mostra como saber **quantos** estão, e como ligar um alarme que avisa sozinho antes de o cliente perder tráfego.


:::info
**Em poucas palavras:** `show cgnat pool` mostra quantos assinantes estão em cada faixa de uso do próprio bloco. `utilisation-alarm <limiar>` grava uma linha no log quando um assinante cruza o limiar, uma vez por travessia.

:::

# O histograma: a forma do uso

A pergunta "quantos?" decide se você tem um cliente infectado ou um pool mal dimensionado.

```
show cgnat pool
```

Junto da capacidade do pool, ele imprime a distribuição de quanto cada assinante está usando do próprio bloco:

```
utilisation  2 subscriber(s) holding a block
   75-89%  1
      100%  1
alarm at     75% of a subscriber's block
```

A **forma** importa mais do que a média. Com 200 mil assinantes, um pool pode parecer metade vazio enquanto mil clientes estão colados no limite. A média não mostra isso. O que resolve é ver quantos estão perto do fim do bloco, e se esse número está crescendo.


:::info
O histograma é calculado na hora em que você roda o comando, percorrendo os mapas de portas que o alocador já mantém. Nada é contado por pacote e a tabela de sessões não é tocada: rodar isso num equipamento carregado não custa tráfego.

:::

# O alarme: aviso antes da exaustão

O alarme vem **desligado**. Para ligar, por pool:


1. Defina o limiar (de 1 a 100, em % do bloco do assinante):

   ```
   configure
    nat
     cgnat
      pool residencial
       utilisation-alarm 75
       exit
      exit
     exit
    commit
   ```
2. Pronto: é ajuste **aplicado no lugar**. Ligar, mudar ou desligar não derruba ninguém. Para desligar, use `no utilisation-alarm`.

Quando um assinante cruza o limiar, sai **uma** linha no log do dataplane (o plano que encaminha os pacotes), com nível de aviso. Ela diz quem é, quanto está usando e o que ela antecipa:

```
subscriber 5 of pool residencial is 75% through its 512 ports on 200.150.10.7:
past the 75% alarm. RFC 8158 natEvent 12 would only report this once the
customer had already started losing traffic.
```

A última frase é o motivo de o alarme existir. O `natEvent 12` reporta a exaustão, ou seja, o instante em que o cliente **começou a perder tráfego**, quando a ligação para o suporte já está na fila. O alarme reporta o caminho até lá.

## Uma vez por travessia

O alarme fala **uma vez por travessia**, não uma vez por alocação. Depois da linha, o assinante pode continuar enchendo que nada mais é dito.


:::info
Isso é desenho, não economia. Uma linha por alocação acima do limiar geraria um log que ninguém consegue guardar, e quem dispara o alarme é justamente quem aloca mais rápido. **Dez pontos de histerese** limpam a marca: a marca só é limpa quando o uso cai 10 pontos abaixo do limiar. Assim, um assinante parado exatamente em cima do limiar não gera uma linha cada vez que uma porta é liberada e tomada de novo.

:::

O alarme é avaliado **só onde uma porta é tomada**, porque é só ali que o uso sobe. Consequência prática: um assinante que esvaziou o bloco e nunca mais alocou nada mantém a marca levantada. Não é resposta errada, é estado parado: o alarme fala de assinante **enchendo**, e quem parou de pedir portas não está enchendo.

# Como saber se deu certo

Rode `show cgnat pool`. A última linha do histograma deve mostrar o limiar que você configurou, por exemplo `alarm at     75% of a subscriber's block`.

# Ver também

* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — a visão geral e o diagnóstico de um assinante
* [Blocos estendidos e a reserva](/s/wiki/doc/blocos-estendidos-e-a-reserva-22l6FtiWLG)
