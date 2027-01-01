# BGP: policy-options numa sessão

Esta página é o resumo de `policy-options` para quem trabalha com BGP: como a política se organiza, como aplicá-la num vizinho e como conferir o que ela faz. A referência completa está em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).


:::info
**Em poucas palavras:** a política é escrita uma vez, com nome, e aplicada em cada vizinho como `import` (o que entra) ou `export` (o que sai). O formato é o do Junos. Uma rota que nenhum term decidiu é **aceita**.

:::

# Um exemplo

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

# O que cada nível aceita

| Nível | Comando | O que faz |
|-------|---------|-----------|
| `policy-options` | `prefix-list <nome>` | Cria ou edita uma lista de redes e entra nela. Dentro, uma rede por linha (`<rede>/<tamanho>`, sem bits de host) e `no <rede>` para tirar. |
| `policy-options` | `community <nome> members <asn:valor>...` | Um conjunto nomeado de communities. Digitar de novo o mesmo nome substitui. |
| `policy-options` | `as-path <nome> <expressão>` | Uma expressão regular de AS-path com nome. |
| `policy-options` | `policy-statement <nome>` | Cria ou edita uma política e entra nela. |
| `policy-options` | `no <declaração>` | Remove uma lista, uma community, um as-path ou uma política. |
| `policy-statement` | `term <nome>` | Cria ou edita um term e entra nele. |
| `policy-statement` | `no term <nome>` | Remove o term inteiro. |
| `term` | `from ...`, `set ...`, `then ...` | As três partes, na tabela abaixo. |
| `term` | `no <declaração>` | Remove um `from`, um `set` ou o `then`. |

Um nome, de lista, community, as-path ou política, tem letras, números, `.`, `_` e `-`, até 32 caracteres. Um `then` novo substitui o anterior do mesmo term: vale a última palavra dita.

# As três partes de um term

Cada `term` é avaliado na ordem em que foi digitado:

| Parte | O que diz |
|-------|-----------|
| `from` | O que a rota precisa casar: `prefix-list <nome>`, `route-filter <rede> exact\|orlonger\|longer\|upto /<n>`, `community <nome>`, `as-path <nome>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Várias do mesmo tipo valem como "ou"; de tipos diferentes, como "e". Sem `from`, o term casa com tudo. |
| `set` | O que muda na rota: `local-preference <n>`, `community add\|set\|delete <nome>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <endereço>`. |
| `then` | Como o term termina: `accept` ou `reject` param a avaliação; `next term`, ou nenhum `then`, aplica os `set` e segue para o próximo term; `next policy` passa a rota para a próxima política de uma cadeia. |

**Uma rota que nenhum term decidiu é aceita**, no `import` e no `export`, como no Junos. Para rejeitar o resto, use `default-action reject` na política, ou termine com um term sem `from` e com `then reject`.

Estas tabelas são o resumo. Todas as condições e ações, as cadeias de políticas, o `default-action` e os outros lugares onde uma política se aplica estão em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

# Aplicar no vizinho

A política é aplicada dentro da família de endereço do BGP, por vizinho ou peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

A caixa traduz cada política aplicada para o que o roteamento entende. Na configuração em vigor, o vizinho aparece com `route-map PO-DO-TRANSITO-IN in`. Os nomes começados por `PO-` são dessa tradução: uma `route-map` ou uma `prefix-list` digitada à mão com esse começo é recusada.

**O que foi medido**, num laboratório com dois enlaces para o mesmo trânsito e um terceiro AS atrás dele:

* o `import` com `then reject` tirou do enlace o prefixo do outro AS;
* `set local-preference 200` num enlace fez dele o caminho escolhido, e o dataplane passou a encaminhar só por ele;
* o `export` com `as-path-prepend` e `community add` chegou ao vizinho assim;
* sem as linhas de `import` e `export`, nada disso aconteceu.

# Conferir: `show policy` e `test policy`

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

* O teste parte só do prefixo. Uma condição que o prefixo sozinho não responde (community, as-path, protocolo, tag, métrica) não é adivinhada: o term aparece como "decide, se a rota tiver aquilo", e o teste segue como se não tivesse, para você ver os dois caminhos.
* Quando nenhum term decide, a resposta diz os dois padrões: aceito num vizinho BGP, não exportado para OSPF ou IS-IS.


:::info
Em modo de configuração, `show policy` olha a **candidata**, o que você está escrevendo e ainda não aplicou. O `test policy` existe só no modo operacional e testa a política em vigor: para testar uma mudança, faça o `commit` e teste em seguida, ou leia a candidata com `show policy`.

:::

Os testes com uma rota descrita ou com uma rota da caixa estão em [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz).

# Ver também

* [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) — a página que reúne este assunto
* [policy-options: aplicar no BGP](/s/wiki/doc/policy-options-aplicar-no-bgp-rBPicOJhHS) — cadeias, default, network, agregado e anúncio condicional
