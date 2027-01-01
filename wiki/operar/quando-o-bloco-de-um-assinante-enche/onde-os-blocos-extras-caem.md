# Onde os blocos extras caem

Esta página explica em qual endereço público e em qual faixa de portas cai o bloco extra de um assinante, e como ajustar isso com `block-stride`.


:::info
**Em poucas palavras:** sempre que der, o bloco extra cai no **mesmo endereço público** do assinante. Dentro desse endereço, `block-stride` decide se os blocos ficam colados ou afastados.

:::

# O mesmo endereço público, sempre que der

O bloco extra cai, sempre que possível, **no mesmo endereço público** do assinante. Esse é o **pareamento de endereço** que a RFC 4787 REQ-2 descreve e que a RFC 6888 REQ-2 exige como padrão de um CGNAT.

Por que importa: um cliente que sai por dois endereços ao mesmo tempo aparece como dois computadores para quem está do outro lado. É o que faz uma chamada SIP conectar e ficar sem áudio: a mídia é anunciada num endereço e o sinal veio de outro.

É **preferência, não regra**. Se não houver bloco livre naquele endereço, a caixa entrega outro qualquer em vez de deixar o cliente sem tráfego. Quanto disso valeu no seu pool está em `show cgnat blocks`:

```
  RFC 4787 REQ-2 paired: 412 of 419 extension(s) on the holder's own address
```

# A distância entre os blocos: `block-stride`

`block-stride` decide a distância entre os blocos de um mesmo assinante **dentro** desse endereço:

```
configure
 nat
  cgnat
   pool residencial
    block-stride 1
    exit
   exit
  exit
 commit
```

| Valor | O que acontece | Por que escolher |
|-------|----------------|------------------|
| `0` (padrão) | o bloco livre mais próximo no endereço do assinante | funciona bem sem pensar nisso |
| `1`   | colados: o segundo bloco começa onde o primeiro termina | o assinante fica com um intervalo contínuo, bom para responder ofício e investigação |
| `n`   | `n × block-size` portas de distância, no mesmo endereço público | espalha o assinante, para que observar um intervalo de fora diga pouco sobre um cliente |

Regras:

* vale só em pool **dinâmico** e é recusado num determinístico. Ali a extensão sai da reserva, que tem a própria regra de posição, e a distância nunca seria lida;
* trocar a distância é aplicado **no lugar**: ninguém cai e nenhum bloco já entregue se move. Vale do próximo bloco em diante;
* nunca custa tráfego: se o bloco apontado já estiver com outro assinante, a caixa entrega outro qualquer.

# Como saber se deu certo

`show cgnat blocks` conta os dois casos:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Só zeros na primeira coluna quer dizer que a distância escolhida não cabe nesta caixa. A caixa avisa no momento em que o pool é criado e diz qual distância serve.

# Próximo passo

[Limites por assinante](/s/wiki/doc/limites-por-assinante-xGMs42dstU)
