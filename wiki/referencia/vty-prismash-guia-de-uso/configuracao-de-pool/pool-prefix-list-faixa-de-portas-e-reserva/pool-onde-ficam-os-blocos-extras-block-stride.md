# Pool: onde ficam os blocos extras (block-stride)

Esta página explica o `block-stride`: a distância entre os blocos que um mesmo assinante segura num pool BPA. Ele decide se o assinante fica com uma faixa contínua de portas ou espalhado.


:::info
**Em poucas palavras:** `0` (padrão) põe o bloco extra onde houver um livre; `1` cola os blocos; um número maior os afasta. Só vale em `mode bpa`. Ele nunca custa tráfego: se não der para seguir a distância, a caixa entrega outro bloco qualquer.

:::

# Os valores

| Valor | O que acontece |
|-------|----------------|
| `0` (padrão) | o bloco extra vai para onde o pool tiver um livre — comportamento de sempre |
| `1`   | os blocos ficam **colados**: o segundo começa onde o primeiro termina |
| `n`   | os blocos ficam `n × block-size` portas afastados, no mesmo endereço público |

* **Colado (**`**1**`**)** deixa o assinante com uma faixa contínua de portas. É a opção para quem atende ofício e investigação: uma faixa em vez de várias, e o técnico que olha um horário não precisa cruzar três intervalos separados.
* **Afastado (**`**n**` **maior)** espalha o assinante pela faixa de portas do próprio endereço público. É a opção para quem quer que observar um intervalo de portas de fora diga o mínimo possível sobre um cliente.

Nenhuma das duas é obviamente certa; por isso é um ajuste. O padrão é o comportamento antigo: uma configuração escrita antes de o `stride` existir se comporta igual quando a caixa passa a rodar uma versão nova.

# Só em `mode bpa`

Num pool determinístico o bloco extra vem da reserva, que é um conjunto à parte, e a distância não se aplica a ele. O `commit` recusa a combinação, em vez de guardar um ajuste que nunca teria efeito. A frase da recusa está em [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE).


:::info
**O** `**stride**` **nunca custa tráfego a um cliente.** Se o bloco que a distância aponta já estiver com outro assinante, ou se o assinante estiver no fim da faixa de portas do seu endereço público, a caixa entrega **outro bloco qualquer** em vez de recusar. O cliente continua funcionando; o que muda é só onde o bloco caiu.

:::

# Como saber se deu certo

`show cgnat blocks` conta os dois casos:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Só zeros na primeira coluna, com números na segunda, quer dizer que a distância escolhida **não cabe** nesta caixa.

## Por que a distância pode não caber: vários workers

Isso acontece quando a máquina roda com vários workers. Os blocos são divididos entre eles, e um assinante só pode receber blocos da fatia do seu próprio worker. A caixa avisa no momento em que o pool é criado e diz qual distância serve:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

São **três** linhas, e o dataplane as escreve inteiras: a primeira passa de 170 colunas e a última de 100, então num console de 80 o terminal é que dobra. Para procurar a frase na tela, procure o começo dela, não uma linha que termina onde a sua janela termina.

É um aviso e não uma recusa, de propósito. O número de workers é ajuste de inicialização, e uma configuração recusada por causa dele deixaria o pool **sem subir** depois de um reinício — o que derruba todo mundo, para atender a uma preferência de arrumação.

# Ver também

* [Pool: prefix-list, faixa de portas e reserva](/s/wiki/doc/pool-prefix-list-faixa-de-portas-e-reserva-eAA1Wnl7zp) — a página que reúne este assunto
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a visão geral
