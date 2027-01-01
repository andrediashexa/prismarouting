# policy-options: qual política decidiu esta rota

Esta página mostra o `show policy route`: para uma rota que a caixa tem, ele diz em cada lugar por onde ela passou qual term a decidiu e o que o roteamento de fato fez. Use quando uma rota não chegou onde devia e você quer saber em que ponto ela parou.


:::info
**Em poucas palavras:** o roteamento não guarda qual term decidiu cada rota, só quantas rotas cada term casou. Por isso a resposta é **simulada**, como no `test policy ... rib`, e posta ao lado do que o roteamento fez. Se os dois discordam, vale o roteamento.

:::

# Um exemplo

```
prisma> show policy route 203.0.113.0/24
route 203.0.113.0/24
  neighbor 10.0.0.2 import: UP+TAIL
    simulated: accept, by UP term cust
    FRR: the path from 10.0.0.2 is in the BGP table: accepted
  table-policy: TBL
    simulated: accept, by no term: the default of the use
    FRR: zebra holds it from BGP
  fib-policy bgp: FIB
    simulated: accept, by term c
    FRR: zebra installed it
  ospf export, from bgp: OEXP
    simulated: accept, by term c
    FRR: ospfd originates it, as external
  neighbor 10.2.0.2 export: DN
    simulated: accept, by term mine
    FRR: advertised to 10.2.0.2
```

Leia de cima para baixo, como o caminho da rota: entrou pelo `import` de `10.0.0.2`, passou pela `table-policy` e pela `fib-policy`, foi exportada para o OSPF e anunciada para `10.2.0.2`. Em cada ponto:

* `simulated:` é o term que a simulação diz ter decidido;
* `FRR:` é o que o roteamento fez: o caminho na tabela do BGP, o anúncio ao vizinho, a rota na tabela do roteamento e no encaminhamento, o LSA externo do OSPF.

# O comando

| Comando | Modo | O que mostra |
|---------|------|--------------|
| `show policy route <prefixo> [vrf <nome>]` | operacional e configuração | Qual política decidiu a rota em cada lugar por onde ela passou, ao lado do que o roteamento fez. |

# Como ler os casos especiais

* **Simulação e roteamento discordam:** a linha diz.
* **A simulação precisou supor algo que não sabia:** ela diz também que a resposta do roteamento é a que vale.
* **Rota com o próprio AS da caixa no caminho:** o BGP a descarta antes de qualquer política, e ela aparece assim, e não como recusa da política.
* **Origem do default, anúncio condicional e supressão de agregado:** não são sobre uma rota, e não aparecem aqui. Os contadores do `show policy <política>` dizem o que eles casaram (veja [policy-options: show policy e os contadores](/s/wiki/doc/policy-options-show-policy-e-os-contadores-I2SU3nvesW)).

# Ver também

* [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) — a página que reúne este assunto
