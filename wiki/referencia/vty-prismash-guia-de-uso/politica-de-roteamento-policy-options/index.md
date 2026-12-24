# Política de roteamento (policy-options)

Referência de tudo o que `policy-options` aceita no `prismash`: listas de prefixos, communities, large e extended communities, expressões de AS-path, políticas com seus terms, onde uma política é aplicada e como conferi-la antes e depois - quantas rotas cada term casou, o que ela faria com uma rota e qual política decidiu uma rota que a caixa tem. Para quem escreve filtros de BGP ou decide o que entra no OSPF e no IS-IS.

A política é escrita uma vez, com nome, no formato do Junos, e aplicada em quantos lugares for preciso. A caixa a traduz para o que o roteamento entende no `commit`.

# Os níveis e os prompts

`policy-options` é um nível do modo de configuração, e dentro dele há outros dois, um dentro do outro:

| Nível | Como se entra | Prompt | O que se digita ali |
|-------|---------------|--------|---------------------|
| `policy-options` | `policy-options` em `[edit]` | `prisma# [edit policy-options]` | listas, communities, as-paths e políticas |
| lista de prefixos | `prefix-list <nome>` | `prisma# [edit policy-options / prefix-list <nome>]` | uma rede por linha  |
| política | `policy-statement <nome>` | `prisma# [edit policy-options / policy-statement <nome>]` | os terms            |
| term  | `term <nome>` dentro da política | `prisma# [edit ...ptions / policy-statement <nome> / term <nome>]` | `from`, `set` e `then` |

Um prompt maior que 44 caracteres guarda o **fim**, que é onde a próxima linha vai cair; por isso o do term começa com `...`. Entrar num nível com nome já cria o que ele nomeia: uma lista ou um term recém-criado existe antes de ter qualquer coisa dentro.

Em qualquer nível, `exit` sobe um nível e `top` volta para `[edit]`. `?` e TAB listam o que o nível aceita.

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```

A mesma política, na forma em que a caixa a salva e em que você pode digitá-la ou colá-la:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

# O nível `policy-options`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `prefix-list` | `<nome>`  | cria ou edita uma lista de redes e entra nela |
| `community` | `<nome> members <asn:valor>...` | um conjunto nomeado de communities. Cada membro é `ASN:valor`, os dois de 0 a 65535. Digitar o mesmo nome de novo **substitui** o conjunto |
| `large-community` | `<nome> members <asn:valor:valor>...` | um conjunto nomeado de large communities (RFC 8092). Cada parte vai de 0 a 4294967295. Digitar o mesmo nome de novo substitui o conjunto |
| `extended-community` | `<nome> members rt:<asn>:<valor>\|soo:<asn>:<valor>...` | um conjunto nomeado de extended communities: route target (`rt`) e site of origin (`soo`). O primeiro campo é um ASN ou um endereço IPv4. Com ASN de até 65535 o valor vai até 4294967295; com ASN maior ou com endereço, até 65535 |
| `as-path` | `<nome> <expressão>` | uma expressão regular de AS-path com nome. Aspas em volta são tiradas. Digitar o mesmo nome de novo substitui a expressão |
| `policy-statement` | `<nome>`  | cria ou edita uma política e entra nela |
| `no`    | `<declaração>` | remove uma lista, uma community, um conjunto de large ou extended communities, um as-path ou uma política, com tudo o que ela tem dentro |

Um nome, de lista, community, as-path, política ou term, tem letras, números, `.`, `_` e `-`, começa por letra ou número e tem até 32 caracteres.

Na expressão de AS-path, `_` é a regra do roteamento: qualquer fronteira (começo, fim, espaço ou vírgula), não um sublinhado. Uma expressão que não compila é recusada na hora.

## Dentro de `prefix-list <nome>`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `<rede>` | endereço/tamanho | põe a rede na lista. IPv4 e IPv6 podem ficar na mesma lista. Os bits de host têm de ser zero: `10.0.0.1/8` é recusado |
| `no`    | `<rede>`  | tira a rede da lista |


:::info
**Uma rede numa lista casa só com ela mesma**, com aquele tamanho exato. `203.0.113.0/24` na lista não casa `203.0.113.128/25`. Para casar também os mais específicos, use `from route-filter` no term, logo abaixo.

:::

## Dentro de `policy-statement <nome>`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `term`  | `<nome>`  | cria ou edita um term e entra nele. Os terms são avaliados **na ordem em que foram criados**, não pela ordem do nome |
| `default-action` | `accept` ou `reject` | o que a política faz com a rota que nenhum term decidiu, no lugar do padrão de onde ela é aplicada. Digitar de novo substitui |
| `no`    | `term <nome>` | remove o term inteiro |

# O term: `from`, `set` e `then`

Um term tem três partes. `from` diz o que a rota precisa casar, `set` diz o que muda nela, `then` diz como a avaliação termina. Todas são opcionais.

## `from`: o que a rota precisa casar

| Condição | Argumento | Casa quando |
|----------|-----------|-------------|
| `from prefix-list` | `<nome>`  | o prefixo da rota está na lista, exatamente |
| `from route-filter` | `<rede> exact` | o prefixo é aquela rede, com aquele tamanho |
| `from route-filter` | `<rede> orlonger` | o prefixo é aquela rede ou um mais específico dentro dela |
| `from route-filter` | `<rede> longer` | o prefixo é um mais específico dentro dela, sem a própria |
| `from route-filter` | `<rede> upto /<n>` | o prefixo está dentro dela, do tamanho dela até `/n`. `n` fica entre o tamanho da rede e 32 (ou 128) |
| `from community` | `<nome>`  | a rota carrega a community do conjunto nomeado |
| `from as-path` | `<nome>`  | o AS-path da rota casa a expressão nomeada |
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` ou `kernel` | a rota veio desse protocolo. `direct` são as redes das próprias interfaces |
| `from tag` | `<0-4294967295>` | a rota carrega essa tag |
| `from metric` | `<0-4294967295>` | a rota tem essa métrica |
| `from neighbor` | `<endereço>` | a rota veio desse vizinho BGP |
| `from family` | `inet` ou `inet6` | o prefixo é IPv4 (`inet`) ou IPv6 (`inet6`). Sem outra condição de prefixo, casa todos os prefixos da família |
| `from origin` | `igp`, `egp` ou `incomplete` | o atributo origin do BGP |
| `from local-preference` | `<0-4294967295>` | a rota tem essa preferência local |
| `from next-hop` | `<endereço>` | o próximo salto do BGP é esse |
| `from large-community` | `<nome>`  | a rota carrega a large community do conjunto |
| `from extended-community` | `<nome>`  | a rota carrega a extended community do conjunto |
| `from validation-state` | `valid`, `invalid` ou `unknown` | o resultado da validação RPKI de origem. `unknown` é a rota que nenhum ROA cobre |
| `from source-vrf` | `<vrf>` ou `default` | a rota foi importada dessa VRF, ou da tabela default. Só numa política de `vrf-import` |
| `from policy` | `<política>` | chama outra política como sub-rotina: se ela rejeita, a rota é rejeitada; se aceita, o term segue. Num term `then reject` é diferente: o term rejeita exatamente o que a sub-rotina aceita, e o que ela rejeita segue para o próximo term (até a 0.148.12 esse caso rejeitava tudo que as outras condições do term pegavam). Um term chama uma política só |

**Condições do mesmo tipo valem como "ou"; de tipos diferentes, como "e".** Duas `from prefix-list` casam uma rota que esteja em qualquer das duas; uma `from prefix-list` e uma `from community` exigem as duas coisas. `from prefix-list` e `from route-filter` são do mesmo tipo: as duas falam do prefixo.

`from tag` e `from metric` valem por um valor só: um segundo, no mesmo term, fica no lugar do primeiro.

`from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` e `from source-vrf` aceitam vários valores, que valem como "ou". Cada combinação deles vira uma regra no roteamento, e um term pode ter no máximo 10 combinações: mais que isso é recusado no `commit`, e a saída é dividir o term em dois.

`from validation-state` só tem sentido com um cache RPKI configurado. Sem cache, toda rota é `unknown`, e o `commit` avisa.

**Um term sem** `**from**` **casa com qualquer rota.** É assim que se escreve o "todo o resto" no fim de uma política.

## `set`: o que muda na rota

| Ação | Argumento | O que faz |
|------|-----------|-----------|
| `set local-preference` | `<0-4294967295>`, `+<n>` ou `-<n>` | a preferência local do BGP, ou somada ou subtraída da que a rota tem |
| `set community` | `add <nome>` | acrescenta as communities do conjunto às que a rota já tem |
| `set community` | `set <nome>` | troca as communities da rota pelas do conjunto |
| `set community` | `delete <nome>` | tira da rota as communities do conjunto |
| `set large-community` | `add`, `set` ou `delete` `<nome>` | acrescenta, troca ou tira as large communities do conjunto |
| `set extended-community` | `add` ou `set` `<nome>` | acrescenta ou troca as extended communities do conjunto. Não há `delete`: o roteamento não sabe tirar extended communities por lista |
| `set as-path-prepend` | `<asn>...` | prepende esses ASNs, na ordem digitada |
| `set as-path-prepend` | `last-as <1-10>` | repete o primeiro AS do caminho (o do vizinho) essa quantidade de vezes |
| `set as-path` | `remove-private` | tira do AS-path todo AS privado (64512 a 65534 e 4200000000 a 4294967294), onde quer que esteja, inclusive o do próprio vizinho |
| `set metric` | `<0-4294967295>` | a métrica: o MED no BGP, o custo no OSPF e no IS-IS |
| `set tag` | `<0-4294967295>` | a tag da rota |
| `set next-hop` | `<endereço>` | o próximo salto no BGP, IPv4 ou IPv6 |
| `set next-hop` | `self`    | num `export`, anuncia esta caixa como próximo salto |
| `set next-hop` | `peer-address` | num `import`, usa o endereço do vizinho como próximo salto |
| `set next-hop` | `discard` | descarta o tráfego para o prefixo: é o blackhole disparado remotamente (RTBH). O próximo salto vira 192.0.2.1 (ou 100::1 no IPv6), que a caixa resolve para um blackhole. Num vizinho eBGP direto, o vizinho precisa de `neighbor <vizinho> disable-connected-check`: sem isso o roteamento não resolve esse próximo salto, a rota não é instalada e o tráfego segue a rota menos específica. O `commit` recusa e diz a linha que falta |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` ou `igp` | o MED do BGP; `igp` usa a métrica do IGP até o próximo salto |
| `set weight` | `<0-65535>` | o peso, que só vale nesta caixa e pesa antes da preferência local |
| `set origin` | `igp`, `egp` ou `incomplete` | o atributo origin |
| `set metric-type` | `1` ou `2` | o tipo da rota externa no OSPF. Só num `export` para o OSPF ou no `default-information` do OSPF |
| `set src` | `<endereço>` | o endereço de origem que a rota instalada leva no Linux, para o que a própria caixa envia por ela. Só numa `fib-policy`. Um term com `set src` IPv4 vale só para rotas IPv4, como se tivesse `from family inet` (e o mesmo para IPv6) |

Os `set` só são aplicados quando o term casa.

## `then`: como o term termina

| Comando | O que faz |
|---------|-----------|
| `then accept` | aceita a rota, com os `set` do term, e **para** a avaliação |
| `then reject` | rejeita a rota e para a avaliação |
| `then next term` | aplica os `set` e segue para o próximo term |
| `then next policy` | aplica os `set` e passa a rota para a próxima política da cadeia. Numa política sozinha, vale o padrão de onde ela é aplicada |
| sem `then` | o mesmo que `then next term` |

Um term tem um `then` só: digitar outro substitui o anterior.

Mudar a rota é sempre `set`. Diferente do Junos, `then` não leva ação: `then local-preference 200` é recusado, e a forma certa é `set local-preference 200` com `then accept`.

## `no` dentro do term

| Comando | O que faz |
|---------|-----------|
| `no from <condição>` | tira aquela condição |
| `no set <ação>` | tira aquela ação |
| `no then <como>` | tira o `then`, e o term volta a seguir para o próximo |

O `no` leva a declaração inteira, como foi digitada: `no from prefix-list CLIENTES`, não `no from`.

# A rota que nenhum term decidiu

O padrão depende de onde a política é usada, como no Junos:

| Onde a política é aplicada | Rota que nenhum term aceitou nem rejeitou |
|----------------------------|-------------------------------------------|
| `import` ou `export` num vizinho BGP | **aceita**                                |
| `export` para OSPF ou IS-IS | **não exportada**                         |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **aceita**: anunciada, ou instalada       |
| `fib-policy`               | **instalada**                             |
| `default-originate policy`, `default-information originate ... policy` | **não conta**: sem um term que aceite, o default não é originado |
| `suppress-policy`          | **não suprimida**                         |
| as duas políticas de `advertise` | **fora**: não é anunciada nem conta como presente |
| `vrf-import ... policy`    | **não importada**: a VRF só recebe o que um term aceitou |

Para rejeitar o resto no BGP, use `default-action reject` na política, ou termine com um term sem `from` e com `then reject`. Para exportar o resto para um IGP, `default-action accept`, ou um term sem `from` e com `then accept`.

Numa cadeia, a rota que nenhum term de uma política decidiu passa para a próxima; o `default-action` de uma política, quando existe, decide ali mesmo.

O resto da política de roteamento tem página própria:

| Página | O que traz |
|--------|------------|
| [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa) | as recusas, uma a uma, e o que fazer |
| [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) | os pontos de aplicação, `show policy` e `test policy` |

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, peer groups e famílias de endereço, onde `import` e `export` são aplicados
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — o OSPF e o IS-IS, e as route-maps e listas escritas na forma do próprio roteamento
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como a política vai para o roteamento e como desfazer
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — `show policy` ao lado dos outros
