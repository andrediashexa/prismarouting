# policy-options: o que é recusado

Tudo o que o `commit` recusa numa política de roteamento, com a mensagem de cada recusa. Esta página faz parte de [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

# O que é recusado

Tudo o que está abaixo é recusado **no prompt**, e nada é guardado na candidata.

| Você digitou | A caixa diz |
|--------------|-------------|
| um nome com caractere fora do permitido ou com mais de 32 | `prefix-list '<nome>': not a name` (ou o tipo que for), e embaixo `a name is letters, digits, '.', '_' and '-', at most 32 characters`; o prompt continua no nível em que estava |
| `10.0.0.1/8` numa lista ou num `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| uma expressão de as-path que não compila | `the expression does not compile`, com o motivo |
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| uma condição que não existe | `from:` seguido da lista das condições |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | a lista do que a condição aceita |
| `set extended-community delete E` | `set extended-community add\|set <name>`: o roteamento não tira extended communities por lista |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |
| um segundo `from policy` no mesmo term | `a term calls one policy` |
| `neighbor ... import [ A A ]` ou dois nomes sem colchetes | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `set next-hop self` numa política aplicada como `import`, `set next-hop peer-address` como `export`, `set metric-type` fora de um `export` para o OSPF | `this policy cannot be applied as import; nothing staged` (ou `export`), com uma linha por term culpado |
| uma ação que não existe | `set:` seguido da lista das ações |
| `set src` numa política aplicada fora de uma `fib-policy` | `cannot be applied on network; nothing staged` (ou onde for), e embaixo `set src is for a fib-policy` |
| numa `fib-policy`, um `set` que não é `src`; numa `table-policy`, um que não é `metric` nem `next-hop`; numa `suppress-policy` ou num `advertise`, qualquer `set` | `set <ação> does nothing on <onde>`, com o que aquele lugar aceita |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, ou um dos comandos novos digitado pela metade | `not how this statement is typed; nothing staged`, e embaixo a forma certa |
| `from protocol` numa política do `default-information` | `from protocol has nothing to match on ospf default-information` (ou `isis`) |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| `no` de algo que não existe | `policy-options has no such statement; nothing removed`, com a declaração |
| `neighbor ... import` ou `export` de uma política que não existe, ou `export` num IGP | `no policy-statement named <nome>` |
| uma `route-map` ou lista com nome começado por `PO-` | `the PO- names belong to policy-options; nothing staged` |
| no `commit`, um term que cita uma `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` ou política que não existe | `policy-statement <política> term <term>: no prefix-list <lista>` (ou o tipo que for); nada é aplicado |
| no `commit`, `set next-hop discard` no `import` de um vizinho eBGP direto sem `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <vizinho> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| no `commit`, políticas que se chamam em roda com `from policy` | `policy-statement <política>: from policy reaches itself again` |
| no `commit`, um term `then reject` com `from policy X`, quando X tem um term com `from policy` que não é `then accept` | `policy-statement <política> term <term>: then reject with from policy X, and ...` |
| no `commit`, duas coisas que o compilador nomearia igual no FRR: uma política chamada `X-SUB` ou `X-NOT` ao lado do mapa que o `from policy X` chama, um term `1-Ta` da política `X` ao lado do term `a` da política `X-T1`, uma comunidade apagada com o mesmo nome da lista de um term | `policy-statement <política>: <um> and <outro> compile to the same FRR route-map <nome>; FRR keeps one object per name, so rename one of them` (ou a lista que for) |
| `vrf-import prisma-bp ...`, ou um `vrf-import` dentro do `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (ou `into it`) |
| `vrf-import red` dentro do `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` fora de `address-family ipv4 unicast` ou `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` numa família que já importa pela política A, ou `vrf-import <vrf>` sem política | `this address family imports through policy A`, e embaixo a forma certa |
| `set next-hop` ou `set extended-community` numa política de `vrf-import`; `from neighbor` nela | `set next-hop does nothing on vrf-import` (ou a ação que for), com o que ela aceita; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` de uma importação que a família não tem | `nothing removed`, e embaixo `this address family does not import <vrf>` |
| `from source-vrf` numa política aplicada fora de um `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |
| no `commit`, um term com mais de 10 combinações | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| no `commit`, uma linha em que a política foi traduzida que o daemon que a aplica recusou, embora a sintaxe tenha passado | `FRR refused <n> line(s) the routing policy compiled to`, com a política, o term e a linha; o commit é desfeito e a caixa volta ao estado anterior |

## O que só existe no BGP, exportado para um IGP

Uma rota de OSPF ou de IS-IS não tem community, AS-path, preferência local nem próximo salto de BGP. Um term que fala dessas coisas é recusado na hora do `export`: a caixa responde `this policy cannot be exported into isis; nothing staged` (ou `ospf`) e, embaixo, uma linha por term culpado, dizendo o term e o que nele `is for BGP routes`.

O que conta como só de BGP: `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`, `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` e `set next-hop`. Vale também para as políticas que a exportada chama com `from policy` ou que vêm depois dela na cadeia. A recusa existe porque ignorar a condição em silêncio exportaria justamente o que o term foi escrito para segurar. Se a mesma lógica serve aos dois, escreva duas políticas: uma para o vizinho BGP, outra para o IGP.


:::warning
**Confira com** `**show policy <política>**` **e** `**test policy**` **antes do** `**commit**`**.** Uma política aplicada num vizinho decide o que a sessão carrega: um term que não faz o que você pensava derruba ou vaza prefixos na sessão inteira. O term pode ser digitado antes da lista que ele cita, mas o `commit` recusa um term que cita uma lista que não existe. Uma `prefix-list` que existe e está **vazia** não casa rota nenhuma: o term que depende só dela não pega nada. E lembre que, num vizinho BGP, o que nenhum term decide é **aceito**; para anunciar só o que as listas dizem, termine a política com um term que rejeita o resto.

:::

## Quantas rotas cada term casou

`show policy <política>` termina com os contadores: em cada lugar onde a política é aplicada, quantas rotas cada term casou. Vêm do próprio roteamento - o processo que roda aquele uso (`bgpd` no BGP, `ospfd` e `isisd` na exportação para o IGP, `zebra` na `fib-policy`) conta quantas vezes cada cláusula casou - e a caixa devolve cada cláusula ao term, e à política dentro da cadeia, de onde ela veio:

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

* **Conta casamentos, não rotas.** Uma rota avaliada de novo - um soft reset, uma atualização do vizinho - conta de novo. O número sobe com as rotas, mas não é o tamanho da tabela.
* **Dois lugares que aplicam a mesma política dividem o contador.** Dois vizinhos com `import UP` são uma conta só; a lista de lugares aparece acima dela.
* `**-**` **e** `**no counter**` **não são zero.** `-` é um term que não existe naquele uso (um `from protocol` de outro protocolo, por exemplo). `no counter` é um processo que não respondeu por aquela política - não está rodando, ou não a tem.

## Testar com uma rota descrita: `test policy ... route`

Em vez de só o prefixo, descreva a rota e diga onde a política está: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` e `weight`. Listas vão separadas por vírgula, sem espaço: `community 65001:10,65001:20`, `as-path 65001,64512`. Uma cadeia se testa com o nome das políticas ligado por `+`: `UP+TAIL`.

```
prisma> test policy UP+TAIL route 203.0.113.0/24 neighbor 10.0.0.2 community 65001:10 as-path 65001
at import: UP+TAIL
  bgpd, route-map PO-UP+TAIL-IN
  the route: as described: a list not given is none, a value not given is not
  known
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10
    large-community (none)
    extended-community (none)
    as-path 65001
  UP term cust: match
      then accept
result: accept, by UP term cust
  the route after the sets:
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10 65000:538
    large-community (none)
    extended-community (none)
    as-path 65001
    local-preference 200
```

O `at` diz em que uso: `import` (o padrão), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocolo>`, `isis <protocolo>` e `fib <protocolo>`. Isso muda a resposta: o que acontece com a rota que nenhum term decidiu, o que um `from protocol` casa, e quais `set` valem ali - um `set` que aquele uso ignora aparece como "changes nothing here".

A simulação segue a ordem e as regras do roteamento: a cadeia, o `then next policy`, o `default-action`, o `from policy` (cuja recusa recusa a rota; num term `then reject`, o que ela aceita é recusado e o que ela recusa segue). Uma lista que você não descreveu é vazia; um valor que você não deu é **desconhecido**, e o term que precisa dele não é adivinhado: a resposta diz que supôs que ele não casou, e que vale só se não casar.

**Validação RPKI sem cache.** Sem um cache RPKI sincronizado, o roteamento não casa **nenhum** estado de validação - nem `unknown`. A simulação diz isso quando o estado da rota não é conhecido, e uma rota lida da caixa sem estado RPKI não casa nenhum `from validation-state`, como no roteamento.

## Testar com uma rota que a caixa tem: `test policy ... rib`

`test policy <política> rib <prefixo> [vrf <nome>] [neighbor <endereço>] [at <uso>]` lê a rota da caixa em vez de você descrevê-la: a rota do protocolo do uso na tabela do roteamento para uma exportação para IGP e uma `fib-policy`, e o melhor caminho do BGP para o resto. No `import`, é o caminho que veio do `neighbor` (ou o do melhor caminho); no `export`, o `neighbor` é para quem a rota vai; no `vrf-import`, o `vrf` é a VRF **de onde** a rota vem.

O que a caixa guarda de uma rota importada já passou pela política. Para testar o `import`, a caixa desfaz o que dá para desfazer e diz o resto:

* o que a política aplicada pode mudar é tirado da cópia que o vizinho mandou, quando ela existe - e ela só existe com `neighbor <endereço> soft-reconfiguration inbound`;
* communities que a política só acrescenta são retiradas;
* o que não dá para saber fica desconhecido, e a resposta diz qual atributo;
* uma rota que o `import` recusou só pode ser testada com `soft-reconfiguration inbound`, e sem as communities dela, que aquela cópia não guarda.

## Qual política decidiu esta rota: `show policy route`

O roteamento não guarda qual term decidiu cada rota - só quantas rotas cada term casou. `show policy route <prefixo>` responde com o que dá para saber: em cada lugar por onde a rota passou, o term que decidiu, **simulado** como no `test policy ... rib`, e ao lado o que o roteamento de fato fez - o caminho na tabela do BGP, o anúncio ao vizinho, a rota na tabela do roteamento e no encaminhamento, o LSA externo do OSPF:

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

Se a simulação e o roteamento discordarem, a linha diz; se a simulação precisou supor algo que não sabia, ela diz também que a resposta do roteamento é a que vale. Uma rota que o vizinho mandou com o próprio AS da caixa no caminho é descartada pelo BGP antes de qualquer política, e aparece assim, e não como recusa da política. A origem do default, o anúncio condicional e a supressão de um agregado não são sobre uma rota; os contadores do `show policy <política>` dizem o que eles casaram.

# Ver também

* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a página que reúne este assunto
