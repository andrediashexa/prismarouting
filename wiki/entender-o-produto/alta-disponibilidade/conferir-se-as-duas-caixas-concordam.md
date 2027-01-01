# Conferir se as duas caixas concordam

Esta página mostra como a caixa compara a própria configuração com a da parceira, e como ler o `show cgnat ha`. Para quem mantém um par.


:::info
**Em poucas palavras:** copie a configuração salva da parceira para `/etc/prisma-routing/peer.conf`. Aí o `show cgnat ha` diz se uma troca deixaria cada assinante no mesmo endereço e bloco, e o `commit` recusa mudanças que fariam o par divergir.

:::

# A pergunta que a conferência responde

Uma troca de caixa deixaria cada assinante no mesmo endereço público e no mesmo bloco de portas? `show cgnat ha` responde isso e nada além disso.

# Dar à caixa a configuração da parceira

Para comparar, a caixa precisa ter a configuração da outra. **O VRRP não carrega configuração nenhuma**: a RFC anuncia uma prioridade e um endereço, e nada mais. Então a configuração da parceira chega como arquivo:


1. Na outra caixa, rode `save`. Ele grava `/etc/prisma-routing/prisma-routing.conf`.
2. Copie esse arquivo para `/etc/prisma-routing/peer.conf` desta caixa.

# O `commit` recusa uma mudança que divergiria

Numa caixa que faz par (com `vrrp` em alguma interface e um `peer.conf` legível), uma candidata que mapearia assinantes de forma diferente da parceira é **recusada pelo nome do pool**.

`commit diverge` é a palavra de quem sabe o que está fazendo. Ela existe porque duas caixas não se commitam no mesmo instante: toda ampliação correta diverge o par entre o primeiro commit e o segundo. A página [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) descreve a recusa inteira.

A mesma comparação roda em `commit check` e em `commit`. Uma alteração que afasta o par aparece na hora em que é feita, e não na hora em que a outra caixa é necessária.


:::info
**Numa caixa que não faz par, isto é um aviso e nunca uma recusa**, de propósito. Sem `vrrp` em interface nenhuma, um `peer.conf` ali é material de comparação, e um arquivo em `/etc` não cria um relacionamento que a configuração não declara.

**Numa caixa que faz par, é recusa, com uma palavra que passa por cima.** Toda ampliação de capacidade legítima afasta o par entre o primeiro commit e o segundo. Uma recusa sem saída dispararia em todo procedimento correto, e o jeito de escapar dela viraria parar de copiar a configuração da parceira, o que tira a conferência, não a divergência. Por isso existe o `commit diverge`.

:::

# Como ler o `show cgnat ha`

Exemplo de duas caixas que divergem:

```
prisma> show cgnat ha
  this box
    mapping fingerprint  50e2b92f23c2707c
    pools                residencial

  role
    enp1s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200

  peer, from /etc/prisma-routing/peer.conf
    mapping fingerprint  9e7394fc505d2eff
    pools                residencial
    copied               2026-09-12 09:14:31

  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority

warning: pool 'residencial' does not map subscribers the same way on the two
    boxes, so a failover moves them to other public addresses and port
    blocks, and neither box logs anything
    this box: block-size 2048
    the peer: block-size 1024
```

| Parte | O que diz |
|-------|-----------|
| `this box` | A **impressão digital** do mapeamento desta caixa (um resumo numérico da conta) e os pools |
| `role` | O papel de cada roteador virtual, endereço, MAC virtual e prioridade anunciada |
| `peer, from ...` | A impressão digital da parceira, os pools e **quando o arquivo foi copiado** |
| `the pair` | Se os roteadores virtuais das duas caixas formam um par de verdade |
| `warning: ...` | **Qual pool** difere e **quais linhas** diferem |

Quando as duas concordam, a última parte vira uma frase só:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

# A tela também confere os roteadores virtuais

O arquivo da parceira é a configuração que ela salvou, então carrega os `vrrp` dela também. Duas caixas que mapeiam todo assinante igual ainda podem ser um par que nunca troca. Quando está tudo certo, aparece:

```
  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

Dois achados possíveis, ambos erro de configuração sem sintoma até o dia em que importa:

* **A mesma prioridade nas duas caixas.** A RFC 5798 desempata pelo endereço de origem maior. O par funciona, mas quem fica com o serviço é decidido por algo que ninguém escreveu. O primeiro failover cai onde o endereçamento puser.
* **Um** `**vrid**` **que só uma das caixas sustenta.** Não existe standby para aquele endereço: a caixa que está com ele está sozinha. Endereço virtual diferente sob o mesmo `vrid` é esse mesmo achado duas vezes, uma para cada caixa.

A comparação é pelo `**vrid**` **e pelo endereço**, nunca pelo nome da interface. `enp1s0` aqui pode ser `enp2s0` lá e o par está certo.

# Próximo passo

* [Quais campos precisam ser iguais nas duas caixas](/s/wiki/doc/quais-campos-precisam-ser-iguais-nas-duas-caixas-qlM2daMS5H)
