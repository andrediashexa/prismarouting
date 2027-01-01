# BGP: a mesma política exportada para OSPF e IS-IS

A mesma linguagem de `policy-options` serve para escolher o que entra no OSPF ou no IS-IS. Esta página mostra como, e a diferença importante em relação ao BGP.


:::info
**Em poucas palavras:** `export <política>` dentro do `router ospf` ou do `router isis`. Aqui é o contrário do BGP: a rota que nenhum term aceitou **não** é exportada. E o que só existe no BGP (communities, AS-path) é recusado.

:::

# Um exemplo comentado

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list LOOPBACKS
prisma# [edit policy-options / prefix-list LOOPBACKS] 10.255.0.0/16
prisma# [edit policy-options / prefix-list LOOPBACKS] exit
prisma# [edit policy-options] policy-statement PARA-O-OSPF
prisma# [edit policy-options / policy-statement PARA-O-OSPF] term estaticas
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] from protocol static
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] set metric 77
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] then accept
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] top
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```


1. O term `estaticas` pega as rotas estáticas (`from protocol static`), dá a elas custo 77 e as aceita.
2. `top` volta para `[edit]`.
3. `export PARA-O-OSPF` no `router ospf` redistribui o que a política aceita, e só isso.

# As regras

* **Numa exportação para OSPF ou IS-IS, uma rota que nenhum term aceitou não é exportada**, como no Junos. É o contrário do BGP, onde o que ninguém decidiu passa: aqui, só entra no protocolo o que a política aceitou de propósito.
* `from protocol` diz de onde a rota veio: `static`, `direct` (as redes das interfaces), `kernel`, `bgp`, ou o outro protocolo interno. Um term sem `from protocol` vale para qualquer origem.
* `no export <política>` desfaz.
* No IS-IS, a exportação vale para IPv4 e IPv6 e para os dois níveis.


:::warning
**O que só existe numa rota BGP é recusado numa exportação para OSPF ou IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` e `set next-hop`. Um mapa que ignorasse em silêncio a condição de um term exportaria justamente o que aquele term foi escrito para segurar. A lista completa está em [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa).

:::

# O que foi medido

Num laboratório com uma adjacência OSPF e duas rotas estáticas:

* a política que aceitava só uma delas, com `set metric 77`, fez o vizinho receber aquela rota com custo 77, e só ela;
* com `redistribute static` no lugar da política, as duas chegaram, com o custo padrão.

# Ver também

* [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) — a página que reúne este assunto
* [policy-options: aplicar no OSPF, no IS-IS e na FIB](/s/wiki/doc/policy-options-aplicar-no-ospf-no-is-is-e-na-fib-OF9VfX0YpN) — a referência completa
