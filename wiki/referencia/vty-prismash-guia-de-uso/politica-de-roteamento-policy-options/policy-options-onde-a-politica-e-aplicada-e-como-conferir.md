# policy-options: onde a política é aplicada e como conferir

Onde uma política é aplicada, e como conferi-la com `show policy` e `test policy`. Esta página faz parte de [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

# Onde uma política é aplicada

## Num vizinho BGP: `import` e `export`

Dentro do `router bgp`, na família de endereço, por vizinho ou por peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Comando | O que faz |
|---------|-----------|
| `neighbor <vizinho> import <política>` | a política filtra e altera o que chega desse vizinho |
| `neighbor <vizinho> export <política>` | a política filtra e altera o que se anuncia para ele |

### Uma cadeia de políticas

No lugar de uma política, uma lista entre colchetes: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. A rota passa pelas políticas na ordem; a primeira que aceita ou rejeita decide, e `then next policy` passa a rota adiante com o que o term mudou. O mesmo vale para `export [ ... ]` no OSPF e no IS-IS. Uma política não pode aparecer duas vezes na mesma cadeia.

A política precisa existir: `import` ou `export` de um nome que nenhum `policy-statement` tem é recusado no prompt. Num vizinho BGP as rotas são do BGP, então um term com `from protocol` que não inclua `bgp` não se aplica ali.

Na configuração em vigor o vizinho aparece com a `route-map` em que a política foi traduzida: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, ou `PO-BOGONS+CLIENTES-IN` para uma cadeia. Todos os nomes que começam por `PO-` são dessa tradução, e uma `route-map` ou lista digitada à mão com esse começo é recusada.

## Num IGP: `export <política>`

Dentro do `router ospf` ou do `router isis <nome>`, `export <política>` redistribui para o protocolo o que a política aceita, e só isso:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Comando | Onde | O que faz |
|---------|------|-----------|
| `export <política>` | `router ospf` | redistribui para o OSPF o que a política aceita, vindo de `bgp`, `direct`, `kernel`, `static` ou `isis` |
| `export <política>` | `router isis <nome>` | o mesmo para o IS-IS, vindo de `bgp`, `direct`, `kernel`, `static` ou `ospf`, em IPv4 e IPv6 e nos dois níveis |
| `no export <política>` | nos dois | desfaz a exportação |

`from protocol` é o que escolhe de onde a rota veio; um term sem `from protocol` vale para qualquer origem. A exportação cobre todas as origens desde já, então um term acrescentado depois vale sem digitar o `export` de novo.

O `router ospf6` não tem `export`.

## No BGP, além do vizinho

Dentro do `router bgp`, na família de endereço:

| Comando | O que faz |
|---------|-----------|
| `neighbor <vizinho> default-originate policy <política>` | anuncia a rota default para o vizinho enquanto houver na tabela do BGP uma rota que a política aceita. Os `set` da política vão na default |
| `network <prefixo> policy <política>` | origina o prefixo com os `set` da política; se ela rejeita, o prefixo não é anunciado |
| `aggregate-address <prefixo> [summary-only] [policy <política>] [suppress-policy <política>]` | origina o agregado. `policy` dá os `set` do agregado; `suppress-policy` segura as rotas mais específicas que ela aceita e deixa passar as outras. `summary-only` segura todas, e por isso não vai junto com `suppress-policy` |
| `neighbor <vizinho> advertise <política> exist <condição>` | anuncia o que a primeira política aceita só enquanto existir na tabela uma rota que a condição aceita |
| `neighbor <vizinho> advertise <política> non-exist <condição>` | o contrário: anuncia só enquanto **não** existir. É o anúncio de backup |
| `table-policy <política>` | decide quais das melhores rotas do BGP vão para a tabela de roteamento e para o encaminhamento. A rota rejeitada continua no BGP e continua sendo anunciada; só não é instalada. Aceita `set metric` e `set next-hop` |

O BGP confere a condição do `advertise` a cada 60 segundos. Para menos, `bgp conditional-advertisement timer <segundos>` no `router bgp`.

## Na tabela do roteamento: `fib-policy`

No `[edit]`, uma política por protocolo decide o que entra na tabela de encaminhamento, depois que o protocolo escolheu a rota:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Comando | O que faz |
|---------|-----------|
| `fib-policy bgp\|ospf\|isis\|static <política>` | rota que a política rejeita não é instalada: o protocolo continua com ela, mas o tráfego não a segue. `set src <endereço>` dá à rota instalada o endereço de origem |
| `no fib-policy <protocolo> <política>` | desfaz    |

É assim que se filtra o que o OSPF e o IS-IS instalam: o roteamento não tem filtro de entrada dentro desses protocolos. Vale para IPv4 e IPv6. Uma `fib-policy` só aceita `set src`, e nada que só o BGP tem.

## O default do OSPF e do IS-IS

| Comando | Onde | O que faz |
|---------|------|-----------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <política>` | `router ospf` | sem `always`, origina a default enquanto houver uma rota que a política aceita, entre as que o OSPF redistribui. Com `always`, sempre, com os `set` da política |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <política>` | `router isis <nome>` | a política é aplicada à própria rota default: aceita, a default é originada com os `set` dela; rejeitada, não é |

Aqui o protocolo escolhe as rotas que olha, e `from protocol` é recusado.

## Entre VRFs: `vrf-import`

Dentro do `router bgp <asn> vrf <vrf>` (ou do `router bgp <asn>`, que é a tabela default), na família de endereço, a VRF importa as rotas do BGP de outra VRF, ou da tabela default, pela política:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

| Comando | O que faz |
|---------|-----------|
| `vrf-import <vrf>\|default policy <política>` | a VRF recebe as rotas que a política aceita, com os `set` dela. O que nenhum term aceitou fica de fora |
| `vrf-import <vrf>\|default` | importa tudo, sem política, numa família que ainda não tem política |
| `no vrf-import <vrf>\|default` | desfaz; a política sai junto com a última importação da família |

**Uma política por família de endereço.** O roteamento aplica a mesma política a todas as VRFs que uma família importa, então uma segunda política na mesma família é recusada, e também uma importação sem política numa família que já tem uma. Para tratar cada origem de um jeito, use `from source-vrf` nos terms. Vale para IPv4 e IPv6, cada família com a sua.

Numa importação a política aceita `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` e `set weight`. O próximo salto é o da VRF de origem, e é por ele que o tráfego vai: `set next-hop` é recusado, e também `set extended-community`, porque os route targets são o que o próprio roteamento usa para importar. `from neighbor` é recusado: a rota importada vem de uma VRF, não de um vizinho, e quem diz qual é a VRF é `from source-vrf`.

Não há `rd` nem `route-target` para configurar: o roteamento os escolhe sozinho para esse tipo de importação.

**A VRF do Linux vem de** `**vrf <nome> table <n>**`**.** A VRF do roteamento precisa de uma VRF do Linux com o mesmo nome; declare-a com `vrf red table 10`, na mesma tabela do `vrf 10` das interfaces dela (veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)).

**A sub-rede conectada de uma VRF também atravessa.** Quando a VRF de origem tem `redistribute connected` e a outra a importa, o roteamento instala essa rota no Linux apontando para a própria VRF de origem, sem próximo salto. Desde a 0.149.0 a caixa leva essa rota para o plano de dados por conta própria: a VRF que importa passa a procurar o destino na tabela da VRF de origem. Não há nada a configurar; cada rota levada aparece uma vez no journal, com o nome das VRFs:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

Ela sai sozinha quando a importação é desfeita, e volta sozinha depois de um reinício do plano de dados. Até a 0.148.16 a rota existia no BGP e no Linux, mas não no plano de dados, e um host da sub-rede conectada não era alcançado pela outra VRF.

A `prisma-bp`, e qualquer VRF cujo nome comece por `prisma-`, é da própria caixa: nenhuma rota entra nela nem sai dela, nem por `vrf-import` nem pelo `import vrf` do roteamento digitado à mão.

Uma rota estática pode levar tag: `<prefixo> next-hop <destino> tag <n>` no `router static`, e `from tag <n>` casa com ela. É o jeito de marcar uma estática para um `export` ou para uma condição.

# Conferir: `show policy` e `test policy`

| Comando | Modo | O que mostra |
|---------|------|--------------|
| `show policy` | operacional e configuração | cada política, quantos terms tem e onde o roteamento em vigor a aplica |
| `show policy <política>` | operacional e configuração | a mesma coisa, com os terms como foram digitados e, em cada lugar onde ela é aplicada, quantas rotas cada term casou |
| `test policy <política> <prefixo>` | operacional | o que a política faz com uma rota para aquele prefixo, term por term |
| `test policy <política> route <prefixo> ... [at <uso>]` | operacional | o mesmo para uma rota que você descreve - communities, AS-path, vizinho, MED e o resto -, no lugar onde a política é usada, com a rota depois dos `set` |
| `test policy <política> rib <prefixo> ... [at <uso>]` | operacional | o mesmo para a rota que a caixa tem |
| `show policy route <prefixo> [vrf <nome>]` | operacional e configuração | qual política decidiu uma rota que a caixa tem, em cada lugar por onde ela passou, ao lado do que o roteamento fez |

No modo operacional as duas leem a política aplicada. Em modo de configuração, `show policy` lê a candidata, o que você está escrevendo e ainda não aplicou.

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

Os outros lugares aparecem do mesmo jeito: `neighbor 10.0.0.2 default-originate`, `network 10.40.0.0/24`, `aggregate-address 10.30.0.0/16 policy` ou `suppress-policy`, `neighbor 10.0.0.2 advertise` e, para a condição, `neighbor 10.0.0.2 advertise non-exist`, `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`.

Uma política escrita e ainda não usada em lugar nenhum diz `applied: nowhere in the running routing`. Uma política numa cadeia aparece com a cadeia inteira: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. O `default-action`, quando existe, aparece antes dos terms.

`test policy` percorre os terms na ordem e para no que decide:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

O teste parte só do prefixo. `from family` ele responde pelo prefixo. Uma condição que o prefixo sozinho não responde (community, large ou extended community, as-path, protocolo, tag, métrica, vizinho, origin, preferência local, próximo salto, validação RPKI, VRF de origem, política chamada) não é adivinhada: o term aparece como "decide, se a rota tiver aquilo", e o teste segue como se não tivesse, para você ver os dois caminhos. Um term com `then next policy` termina o teste com `result: next policy, by term <term>`. Uma política com `default-action` termina com `result: reject, by the policy's default-action` (ou `accept`). Quando nenhum term decide e não há `default-action`, a resposta dá os dois padrões:

```
prisma> test policy SAIDA 198.51.100.0/24
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: if the route's community match: reject
      the prefix alone does not say
result: no term decided it
    on a BGP neighbor that is accepted; exported into OSPF or IS-IS it is not
    as a network, aggregate-address, table or FIB policy it is accepted; as the
    routes an origination, a suppression or a conditional advertisement waits
    for, it is not
    imported into a VRF, by vrf-import, it is not
```

# Ver também

* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a página que reúne este assunto
