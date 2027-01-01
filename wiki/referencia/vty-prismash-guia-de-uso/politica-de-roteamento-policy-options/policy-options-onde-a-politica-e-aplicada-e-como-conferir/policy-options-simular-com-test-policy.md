# policy-options: simular com test policy

Esta página mostra como simular uma política antes de confiar nela: com só um prefixo, com uma rota que você descreve, ou com uma rota que a caixa já tem. O `test policy` existe no modo operacional e testa a política aplicada.


:::info
**Em poucas palavras:** `test policy <política> <prefixo>` é o teste rápido. `... route <prefixo> <atributos> at <uso>` descreve a rota inteira e mostra como ela sai depois dos `set`. `... rib <prefixo>` usa a rota que a caixa tem. A simulação nunca adivinha: o que ela não sabe, ela diz que supôs.

:::

# Testar só com o prefixo

`test policy` percorre os terms na ordem e para no que decide:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

O teste parte só do prefixo:

* `from family` ele responde pelo prefixo.
* Uma condição que o prefixo sozinho não responde (community, large ou extended community, as-path, protocolo, tag, métrica, vizinho, origin, preferência local, próximo salto, validação RPKI, VRF de origem, política chamada) não é adivinhada. O term aparece como "decide, se a rota tiver aquilo", e o teste segue como se não tivesse, para você ver os dois caminhos.

Como o resultado termina:

| Situação | Última linha |
|----------|--------------|
| Um term decide | `result: accept ...` ou `reject`, `by term <term>` |
| Um term com `then next policy` | `result: next policy, by term <term>` |
| Uma política com `default-action` | `result: reject, by the policy's default-action` (ou `accept`) |
| Nenhum term decide e não há `default-action` | `result: no term decided it`, com o padrão de cada lugar |

O último caso:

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

# Testar com uma rota descrita: `test policy ... route`

Em vez de só o prefixo, descreva a rota e diga onde a política está.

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

O que você pode descrever: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` e `weight`.

* Listas vão separadas por vírgula, sem espaço: `community 65001:10,65001:20`, `as-path 65001,64512`.
* Uma cadeia se testa com o nome das políticas ligado por `+`: `UP+TAIL`.

## O lugar do teste: `at`

O `at` diz em que uso: `import` (o padrão), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocolo>`, `isis <protocolo>` e `fib <protocolo>`.

Isso muda a resposta:

* o que acontece com a rota que nenhum term decidiu;
* o que um `from protocol` casa;
* quais `set` valem ali: um `set` que aquele uso ignora aparece como "changes nothing here".

## Como a simulação decide

* Ela segue a ordem e as regras do roteamento: a cadeia, o `then next policy`, o `default-action`, o `from policy` (cuja recusa recusa a rota; num term `then reject`, o que ela aceita é recusado e o que ela recusa segue).
* Uma lista que você não descreveu é vazia.
* Um valor que você não deu é **desconhecido**, e o term que precisa dele não é adivinhado: a resposta diz que supôs que ele não casou, e que vale só se não casar.


:::warning
**Validação RPKI sem cache.** Sem um cache RPKI sincronizado, o roteamento não casa **nenhum** estado de validação, nem `unknown`. A simulação diz isso quando o estado da rota não é conhecido, e uma rota lida da caixa sem estado RPKI não casa nenhum `from validation-state`, como no roteamento.

:::

# Testar com uma rota que a caixa tem: `test policy ... rib`

`test policy <política> rib <prefixo> [vrf <nome>] [neighbor <endereço>] [at <uso>]` lê a rota da caixa em vez de você descrevê-la.

| Uso | Que rota é lida | O que `neighbor` e `vrf` querem dizer |
|-----|-----------------|-----------------------------------|
| Exportação para IGP e `fib-policy` | A rota do protocolo do uso na tabela do roteamento | —                                 |
| `import` | O caminho que veio do `neighbor` (ou o do melhor caminho) | De quem a rota veio               |
| `export` | O melhor caminho do BGP | Para quem a rota vai              |
| `vrf-import` | O melhor caminho do BGP | O `vrf` é a VRF **de onde** a rota vem |

**O cuidado com o** `**import**`**.** O que a caixa guarda de uma rota importada já passou pela política. Para testar o `import`, a caixa desfaz o que dá para desfazer e diz o resto:

* o que a política aplicada pode mudar é tirado da cópia que o vizinho mandou, quando ela existe. Ela só existe com `neighbor <endereço> soft-reconfiguration inbound`;
* communities que a política só acrescenta são retiradas;
* o que não dá para saber fica desconhecido, e a resposta diz qual atributo;
* uma rota que o `import` recusou só pode ser testada com `soft-reconfiguration inbound`, e sem as communities dela, que aquela cópia não guarda.

# Próximo passo

* [policy-options: qual política decidiu esta rota](/s/wiki/doc/policy-options-qual-politica-decidiu-esta-rota-q4mq5rTB6j) — explicar uma rota real, lugar por lugar
