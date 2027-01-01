# Mesma porta em vários endereços e como remover

Esta página explica quantas vezes a mesma porta pública pode ser encaminhada num pool, quais pedidos são recusados e como remover um forward sem atingir o cliente errado.


:::info
**Em poucas palavras:** a mesma porta pode ser vendida **uma vez em cada endereço público** do pool. A mesma porta no mesmo endereço, duas vezes, é recusada. Para remover, cite o assinante quando a porta existir em mais de um endereço.

:::

# A mesma porta serve um assinante por endereço público

O pool tem tantos endereços públicos quantos você deu a ele, e entrega **a mesma faixa de portas a um assinante de cada endereço**. Então `203.0.113.16:1100` e `203.0.113.17:1100` não são a mesma coisa: são duas "tomadas", em dois endereços, que o pool já entregou a dois clientes diferentes.

Por isso a porta 1100 pode ser vendida uma vez **em cada endereço público** do pool:

```
203.0.113.16:1100 -> 10.0.0.4:8080
203.0.113.17:1100 -> 10.0.0.5:80
```

Num pool com quatro endereços públicos, isso é a diferença entre vender aquela porta a um cliente e vendê-la a quatro. Você não escolhe em qual endereço o forward cai: ele cai no endereço do próprio assinante, como sempre.

# O que é recusado

| Pedido | Por que é recusado |
|--------|--------------------|
| A mesma porta, no mesmo endereço público, apontando para dois lugares | é a mesma tomada duas vezes; a recusa nomeia quem já a tem |
| Dois forwards diferentes apontando para a mesma porta do mesmo assinante | um cliente que responde em duas portas públicas deixa de estar pareado |

Exemplo da primeira recusa:

```
public port 1600 on 200.150.0.17 is already forwarded to 100.64.0.5:80
```

# Como remover


1. Apague o forward citando o assinante:

   ```
   configure
    nat
     cgnat
      pool residencial
       no forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
2. Confira que ele sumiu com `show cgnat forward`.

`no forward tcp 6200` sozinho também serve, enquanto aquela porta estiver encaminhada em **um** endereço público só. Se estiver em mais de um, o equipamento recusa e nomeia os assinantes envolvidos, em vez de remover o primeiro que encontrar. Remover o forward de um cliente que você não citou é o tipo de coisa que se descobre pelo telefone:

```
error: forward tcp 6200 is configured for more than one subscriber
    on different public addresses: 100.64.0.5, 100.64.0.6
    name the subscriber: no forward tcp 6200 to <private-ip> <private-port>
```

Os endereços da segunda linha são os **assinantes**, os endereços privados que você citaria no comando, e não os públicos onde o encaminhamento caiu. São eles que a terceira linha pede.

A recusa vem em três linhas, dentro da largura do console, para que o comando a digitar (no fim) não se perca numa quebra de linha do terminal.

# Como saber se deu certo

`show cgnat forward` não lista mais o forward removido, e os forwards dos outros assinantes continuam lá.

# Ver também

* [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) — a visão geral
* [Forward em pool dinâmico: o bloco preso](/s/wiki/doc/forward-em-pool-dinamico-o-bloco-preso-ECFaLEukON)
