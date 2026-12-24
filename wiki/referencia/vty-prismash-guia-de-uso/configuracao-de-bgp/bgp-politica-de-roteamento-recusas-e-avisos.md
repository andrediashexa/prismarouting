# BGP: política de roteamento, recusas e avisos

A política de roteamento aplicada às sessões BGP, o que é recusado antes de chegar ao roteamento e o que é só avisado. Esta página faz parte de [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).

# Política de roteamento: `policy-options`

A política é escrita uma vez, com nome, e aplicada em cada vizinho como `import` (o que entra) ou `export` (o que sai). O formato é o do Junos. As listas nomeadas e as políticas ficam em `policy-options`:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

O que cada nível de `policy-options` aceita:

| Nível | Comando | O que faz |
|-------|---------|-----------|
| `policy-options` | `prefix-list <nome>` | cria ou edita uma lista de redes e entra nela; dentro, uma rede por linha (`<rede>/<tamanho>`, sem bits de host) e `no <rede>` para tirar |
| `policy-options` | `community <nome> members <asn:valor>...` | um conjunto nomeado de communities; digitar de novo o mesmo nome substitui |
| `policy-options` | `as-path <nome> <expressão>` | uma expressão regular de AS-path com nome |
| `policy-options` | `policy-statement <nome>` | cria ou edita uma política e entra nela |
| `policy-options` | `no <declaração>` | remove uma lista, uma community, um as-path ou uma política |
| `policy-statement` | `term <nome>` | cria ou edita um term e entra nele |
| `policy-statement` | `no term <nome>` | remove o term inteiro |
| `term` | `from ...`, `set ...`, `then ...` | as três partes, na tabela abaixo |
| `term` | `no <declaração>` | remove um `from`, um `set` ou o `then` |

Um nome — de lista, community, as-path ou política — tem letras, números, `.`, `_` e `-`, até 32 caracteres. Um `then` novo substitui o anterior do mesmo term: vale a última palavra dita.

Cada `term` é avaliado na ordem em que foi digitado, e tem três partes:

| Parte | O que diz |
|-------|-----------|
| `from` | o que a rota precisa casar: `prefix-list <nome>`, `route-filter <rede> exact\|orlonger\|longer\|upto /<n>`, `community <nome>`, `as-path <nome>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Várias do mesmo tipo valem como "ou"; de tipos diferentes, como "e". Sem `from`, o term casa com tudo |
| `set` | o que muda na rota: `local-preference <n>`, `community add\|set\|delete <nome>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <endereço>` |
| `then` | como o term termina: `accept` ou `reject` param a avaliação; `next term`, ou nenhum `then`, aplica os `set` e segue para o próximo term; `next policy` passa a rota para a próxima política de uma cadeia |

**Uma rota que nenhum term decidiu é aceita**, no `import` e no `export`, como no Junos. Para rejeitar o resto, use `default-action reject` na política, ou termine com um term sem `from` e com `then reject`.

As tabelas acima são o resumo. Todas as condições e ações, as cadeias de políticas, o `default-action` e os outros lugares onde uma política se aplica estão em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

A política é aplicada dentro da família de endereço do BGP, por vizinho ou peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

A caixa traduz cada política aplicada para o que o roteamento entende. Na configuração em vigor, o vizinho aparece com `route-map PO-DO-TRANSITO-IN in`. Os nomes começados por `PO-` são dessa tradução: uma `route-map` ou uma `prefix-list` digitada à mão com esse começo é recusada.

Medido num laboratório com dois enlaces para o mesmo trânsito e um terceiro AS atrás dele:

* o `import` com `then reject` tirou do enlace o prefixo do outro AS;
* `set local-preference 200` num enlace fez dele o caminho escolhido, e o dataplane passou a encaminhar só por ele;
* o `export` com `as-path-prepend` e `community add` chegou ao vizinho assim;
* sem as linhas de `import` e `export`, nada disso aconteceu.

## Conferindo uma política: `show policy` e `test policy`

`show policy` lista as políticas, quantos terms cada uma tem e onde o roteamento em vigor as aplica. Com o nome, mostra os terms como foram digitados:

```
prisma> show policy
policy-statement UP
  terms: 2
  applied: neighbor 10.0.0.2 import, ospf export
```

`test policy <política> <prefixo>` mostra o que a política faz com uma rota para aquele prefixo, term por term, antes de você aplicá-la em qualquer lugar:

```
prisma> test policy UP 198.51.100.0/23
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: reject
      matches
result: reject, by term 20
```

O teste parte só do prefixo. Uma condição que o prefixo sozinho não responde - community, as-path, protocolo, tag, métrica - não é adivinhada: o term aparece como "decide, se a rota tiver aquilo", e o teste segue como se não tivesse, para você ver os dois caminhos. Quando nenhum term decide, a resposta diz os dois padrões: aceito num vizinho BGP, não exportado para OSPF ou IS-IS.

Em modo de configuração, `show policy` olha a candidata, ou seja, o que você está escrevendo e ainda não aplicou. O `test policy` existe só no modo operacional e testa a política em vigor: para testar uma mudança, faça o `commit` e teste em seguida, ou leia a candidata com `show policy`.

## Exportando para OSPF e IS-IS

A mesma política exporta rotas para dentro do OSPF ou do IS-IS. Dentro do `router ospf` ou do `router isis`, `export <política>` redistribui o que ela aceita, e só isso:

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

**Numa exportação para OSPF ou IS-IS, uma rota que nenhum term aceitou não é exportada**, como no Junos. É o contrário do BGP, onde o que ninguém decidiu passa: aqui, só entra no protocolo o que a política aceitou de propósito. `from protocol` diz de onde a rota veio - `static`, `direct` (as redes das interfaces), `kernel`, `bgp`, ou o outro protocolo interno; um term sem `from protocol` vale para qualquer origem.

`no export <política>` desfaz. No IS-IS a exportação vale para IPv4 e IPv6 e para os dois níveis.

**O que só existe numa rota BGP é recusado numa exportação para OSPF ou IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` e `set next-hop`. Um mapa que ignorasse em silêncio a condição de um term exportaria justamente o que aquele term foi escrito para segurar.

Medido num laboratório com uma adjacência OSPF e duas rotas estáticas: a política que aceitava só uma delas, com `set metric 77`, fez o vizinho receber aquela rota com custo 77, e só ela. Com `redistribute static` no lugar da política, as duas chegaram, com o custo padrão.

## Route-maps e listas, a forma do próprio roteamento

`policy-options` é o jeito recomendado, mas não o único: as route-maps e as listas do roteamento continuam aceitas, e são o que um vizinho usa em `neighbor <vizinho> route-map <nome> in|out` e `neighbor <vizinho> prefix-list <nome> in|out`. O que o `prismash` confere delas, digitado no topo do modo de configuração:

| Comando | O que cria |
|---------|------------|
| `ip prefix-list <nome> ...` e `ipv6 prefix-list <nome> ...` | uma lista de prefixos, com `permit`/`deny` e faixa `ge`/`le` |
| `bgp as-path access-list <nome> ...` | uma lista de expressões de AS-path |
| `bgp community-list <nome> ...` e `bgp large-community-list <nome> ...` | uma lista de communities ou de large communities |
| `route-map <nome> permit\|deny <seq>` | uma cláusula de route-map; entra nela |

Dentro de uma cláusula de route-map:

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `match ip address prefix-list` | `<lista>` | rotas IPv4 cujo prefixo está na lista |
| `match ip next-hop prefix-list` | `<lista>` | rotas IPv4 cujo próximo salto está na lista |
| `match ipv6 address prefix-list` | `<lista>` | rotas IPv6 cujo prefixo está na lista |
| `match rpki` | `valid`, `invalid` ou `notfound` | pelo estado da validação de origem (seção RPKI, abaixo) |
| `match as-path` | `<lista>` | pelo AS-path |
| `match community` e `match large-community` | `<lista>` | pelas communities |
| `match metric` | `<0-4294967295>` | pelo MED  |
| `match peer` | `<vizinho>` | pelo vizinho que mandou a rota |
| `set local-preference` | `<0-4294967295>` | qual caminho esta caixa prefere; maior ganha |
| `set metric` | `<valor>`, `+`/`-` valor, `rtt`, `+rtt`, `-rtt`, `igp` ou `aigp` | o MED enviado, substituído ou ajustado |
| `set community` e `set large-community` | `<AS:NN> [additive]` | as communities levadas; `additive` mantém as que já estavam |
| `set next-hop` | `<A.B.C.D>` | o próximo salto anunciado |
| `set as-path prepend` e `set as-path exclude` | `<asn> [<asn> ...]` | alonga o caminho, ou tira ASs dele |
| `set weight` | `<0-4294967295>` | a preferência local desta caixa, nunca anunciada |
| `set origin` | `igp`, `egp` ou `incomplete` | o atributo de origem |
| `call`  | `<route-map>` | roda outra route-map antes de decidir |
| `on-match next` ou `on-match goto <seq>` |           | o que fazer quando a cláusula casa |
| `description` | `<texto>` | para que serve a cláusula |

O que não está nessas tabelas também chega ao roteamento, marcado com `<- not checked`. Os detalhes — a ordem das cláusulas, o que é recusado, a faixa `ge`/`le`, as expressões de AS-path — estão em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# O que é recusado antes de chegar ao roteamento

São recusas de **forma**, não de funcionamento: se o vizinho vai responder não está na configuração, e o equipamento não finge saber.

* **vizinho sem** `**remote-as**` — o FRR recusa qualquer outra sentença dele; numa sessão sem endereço o FRR aceita e deixa o vizinho parado em Idle com AS 0 para sempre, que é pior, então a recusa vale para as duas formas;
* **sessão sem endereço apontada para uma interface que a caixa não tem** — o FRR aceita, o vizinho fica em Idle e nada mais é dito sobre ele;
* **peer group que ninguém declarou** — `neighbor X peer-group IX` sem o `neighbor IX peer-group` que cria o grupo;
* **membro cujo grupo também não tem AS** — o membro herda o AS do grupo, então um vizinho sem AS próprio está certo quando o grupo tem um; o que não pode é nenhum dos dois ter;
* `**update-source**` **apontando para uma interface que a caixa não tem** — o FRR aceita, a sessão sai de lugar nenhum e nunca sobe, e a configuração continua lendo bem.

## Uma route-map citada e nunca definida

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

Esta é a recusa que evita a sessão silenciosa. O roteamento **aceita** apontar um vizinho para uma route-map que não existe: a sessão sobe, fica Established, e não carrega rota nenhuma. Três semanas depois `show bgp summary` mostra uma sessão de pé com zero prefixos, e a configuração continua lendo perfeitamente bem — a política está lá, escrita, apontando para o nada.

A recusa vale para as três formas que foram medidas negando tudo: `neighbor <endereço> route-map`, `redistribute ... route-map` e `network <prefixo> route-map`. A mensagem **nomeia a route-map que falta** e diz as duas saídas: definir a política, ou escrever a cláusula que deixa tudo passar.


:::info
`call` para uma route-map inexistente **não** é recusado, e a diferença foi medida e não deduzida: o roteamento pula uma chamada que não resolve e a cláusula segue adiante, então o prefixo continua sendo anunciado. É uma linha morta, não uma linha perigosa:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

O contrário — uma route-map definida que ninguém usa — também é só aviso. Configuração morta é desarrumação, não perigo, e é exatamente o que fica na caixa entre dois commits de quem monta a política pela política primeiro.

:::


:::info
Numa caixa que **já está** nesse estado a sentença sai como aviso e o commit passa. É de propósito: a mesma verificação roda quando a caixa carrega a configuração salva no boot, e ali ela recusaria o arquivo **inteiro** — uma caixa cuja configuração guardada tem a referência subiria sem nada. Recusa-se o commit que **introduz** a referência; a caixa que já a tem continua podendo ser trabalhada.

:::

# O que é avisado e não recusado

## Uma sessão eBGP sem `maximum-prefix`

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

Um vizinho que vaza a tabela inteira dentro de um equipamento dimensionado para alguns milhares de rotas derruba o equipamento, e o BGP **não impede nada por padrão**: o roteamento aceita cada prefixo que o vizinho mandar até a memória acabar. `maximum-prefix` é a única sentença que derruba a sessão em vez do equipamento, e até aqui nada nesta caixa mencionava que ela estava faltando.

É **aviso e nunca recusa**, e é a decisão certa: um route server, um cliente cuja tabela se conhece pequena e um enlace de laboratório rodam sem limite de propósito. A escolha é de quem opera.


:::info
O aviso **fala uma vez**: ele sai pelos vizinhos que **esta mudança** coloca nesse estado. Uma caixa com três trânsitos deliberadamente sem limite carregaria três avisos em todo commit que fizesse pelo resto da vida, e alarme que está sempre ligado é alarme que ninguém lê.

Sessões **iBGP** ficam de fora por decisão, não por esquecimento: do outro lado está um equipamento do mesmo operador, a tabela é a que este AS já decidiu carregar, e um limite ali dispara quando a rede cresce e não quando alguém vaza. Vale para `remote-as` igual ao AS da própria estrofe e para `remote-as internal`.

Um `maximum-prefix` no **peer group** cobre todos os membros dele — é onde quem tem seis trânsitos põe o limite uma vez só. Já `maximum-prefix-out` não cobre: aquela sentença limita o que **esta** caixa anuncia, que é outro assunto.

:::

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a página que reúne este assunto
