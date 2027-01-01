# policy-options: show policy e os contadores

Esta página mostra como ver as políticas que a caixa tem, onde cada uma está valendo e quantas rotas cada term casou. Use antes do `commit`, para revisar, e depois, para confirmar que a política está pegando o que devia.


:::info
**Em poucas palavras:** `show policy` lista as políticas e onde estão aplicadas. `show policy <política>` mostra os terms e, em cada lugar, os contadores de quantas rotas cada term casou. Em modo de configuração ele lê a candidata, o que você ainda não aplicou.

:::

# Os comandos de conferência

| Comando | Modo | O que mostra |
|---------|------|--------------|
| `show policy` | operacional e configuração | Cada política, quantos terms tem e onde o roteamento em vigor a aplica. |
| `show policy <política>` | operacional e configuração | A mesma coisa, com os terms como foram digitados e, em cada lugar onde ela é aplicada, quantas rotas cada term casou. |
| `test policy <política> <prefixo>` | operacional | O que a política faz com uma rota para aquele prefixo, term por term. |
| `test policy <política> route <prefixo> ... [at <uso>]` | operacional | O mesmo para uma rota que você descreve (communities, AS-path, vizinho, MED e o resto), no lugar onde a política é usada, com a rota depois dos `set`. |
| `test policy <política> rib <prefixo> ... [at <uso>]` | operacional | O mesmo para a rota que a caixa tem. |
| `show policy route <prefixo> [vrf <nome>]` | operacional e configuração | Qual política decidiu uma rota que a caixa tem, em cada lugar por onde ela passou, ao lado do que o roteamento fez. |

No modo operacional, os comandos leem a política aplicada. Em modo de configuração, `show policy` lê a **candidata**: o que você está escrevendo e ainda não aplicou. Os `test policy` estão em [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz) e o `show policy route` em [policy-options: qual política decidiu esta rota](/s/wiki/doc/policy-options-qual-politica-decidiu-esta-rota-q4mq5rTB6j).

# `show policy`: onde cada política está

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

A linha `applied:` diz cada lugar. Os outros lugares aparecem do mesmo jeito:

* `neighbor 10.0.0.2 default-originate`
* `network 10.40.0.0/24`
* `aggregate-address 10.30.0.0/16 policy` ou `suppress-policy`
* `neighbor 10.0.0.2 advertise` e, para a condição, `neighbor 10.0.0.2 advertise non-exist`
* `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`

Outras leituras:

* Uma política escrita e ainda não usada em lugar nenhum diz `applied: nowhere in the running routing`.
* Uma política numa cadeia aparece com a cadeia inteira: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.
* O `default-action`, quando existe, aparece antes dos terms.

# Quantas rotas cada term casou

`show policy <política>` termina com os contadores: em cada lugar onde a política é aplicada, quantas rotas cada term casou.

Eles vêm do próprio roteamento. O processo que roda aquele uso conta quantas vezes cada cláusula casou: `bgpd` no BGP, `ospfd` e `isisd` na exportação para o IGP, `zebra` na `fib-policy`. A caixa devolve cada cláusula ao term, e à política dentro da cadeia, de onde ela veio:

```
prisma> show policy UP
policy-statement UP
  terms: 3
  ...
  applied: neighbor 10.0.0.2 import [ UP TAIL ]
  hits, the routes each term matched, by FRR's counters:
    neighbor 10.0.0.2 import
      bgpd, route-map PO-UP+TAIL-IN
              1  UP term cust
              1  UP term black
              1  UP term bogon
              1  TAIL term t
              1  no term decided: the use's default, accept
  a hit is a clause that matched a route, each time the daemon ran the map: a
  route evaluated again - a soft reset, a change - counts again. One route-map
  serves every place it is applied, and they share its counts.
```

Três coisas para ler certo:

* **Conta casamentos, não rotas.** Uma rota avaliada de novo (um soft reset, uma atualização do vizinho) conta de novo. O número sobe com as rotas, mas não é o tamanho da tabela.
* **Dois lugares que aplicam a mesma política dividem o contador.** Dois vizinhos com `import UP` são uma conta só; a lista de lugares aparece acima dela.
* `-` **e** `no counter` **não são zero.** `-` é um term que não existe naquele uso (um `from protocol` de outro protocolo, por exemplo). `no counter` é um processo que não respondeu por aquela política: não está rodando, ou não a tem.


:::warning
**Confira com** `show policy <política>` **e** `test policy` **antes do** `commit`. Uma política aplicada num vizinho decide o que a sessão carrega: um term que não faz o que você pensava derruba ou vaza prefixos na sessão inteira.

:::

# Próximo passo

* [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz) — ver o que a política faz com uma rota, term por term
