# policy-options: recusas ao escrever a política

Esta página lista o que é recusado **no prompt** enquanto você escreve listas, communities, condições e ações. Nada do que é recusado aqui é guardado na candidata.


:::info
**Em poucas palavras:** a mensagem diz o formato certo. Na maioria dos casos ela lista o que aquela palavra aceita: leia a linha e digite de novo.

:::

# Um exemplo

```
prisma# [edit policy-options] community C members 70000:1
```

A caixa responde `'70000:1' is not a community: ASN:value, each 0-65535`. Cada parte de uma community vai até 65535; para números maiores, use uma `large-community`.

# Nomes e listas

| Você digitou | A caixa diz |
|--------------|-------------|
| Um nome com caractere fora do permitido ou com mais de 32 | `prefix-list '<nome>': not a name` (ou o tipo que for), e embaixo `a name is letters, digits, '.', '_' and '-', at most 32 characters`. O prompt continua no nível em que estava. |
| `10.0.0.1/8` numa lista ou num `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| Uma expressão de as-path que não compila | `the expression does not compile`, com o motivo |
| Uma `route-map` ou lista com nome começado por `PO-` | `the PO- names belong to policy-options; nothing staged` |

# Condições `from`

| Você digitou | A caixa diz |
|--------------|-------------|
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | A lista do que a condição aceita |
| Uma condição que não existe | `from:` seguido da lista das condições |
| Um segundo `from policy` no mesmo term | `a term calls one policy` |

# Ações `set` e `then`

| Você digitou | A caixa diz |
|--------------|-------------|
| `set extended-community delete E` | `set extended-community add\|set <name>`: o roteamento não tira extended communities por lista |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| Uma ação que não existe | `set:` seguido da lista das ações |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |

# Remover

| Você digitou | A caixa diz |
|--------------|-------------|
| `no` de algo que não existe | `policy-options has no such statement; nothing removed`, com a declaração |

# Próximo passo

* [policy-options: recusas ao aplicar a política](/s/wiki/doc/policy-options-recusas-ao-aplicar-a-politica-BQusGjQvta)
