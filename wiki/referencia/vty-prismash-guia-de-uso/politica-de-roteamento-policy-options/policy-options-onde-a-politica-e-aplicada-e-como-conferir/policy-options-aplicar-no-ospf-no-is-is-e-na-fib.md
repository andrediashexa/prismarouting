# policy-options: aplicar no OSPF, no IS-IS e na FIB

Esta página mostra como uma política decide o que entra no OSPF e no IS-IS, o que vai para a tabela de encaminhamento (a **FIB**, a tabela que o dataplane usa para mover pacotes) e quando o IGP origina a rota default.


:::info
**Em poucas palavras:** `export <política>` no `router ospf` ou no `router isis` redistribui só o que a política aceita; o resto **não** é exportado. `fib-policy` é o único jeito de filtrar o que o OSPF e o IS-IS instalam.

:::

# Num IGP: `export <política>`

Dentro do `router ospf` ou do `router isis <nome>`, `export <política>` redistribui para o protocolo o que a política aceita, e só isso:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Comando | Onde | O que faz |
|---------|------|-----------|
| `export <política>` | `router ospf` | Redistribui para o OSPF o que a política aceita, vindo de `bgp`, `direct`, `kernel`, `static` ou `isis`. |
| `export <política>` | `router isis <nome>` | O mesmo para o IS-IS, vindo de `bgp`, `direct`, `kernel`, `static` ou `ospf`, em IPv4 e IPv6 e nos dois níveis. |
| `no export <política>` | nos dois | Desfaz a exportação. |

* `from protocol` é o que escolhe de onde a rota veio. Um term sem `from protocol` vale para qualquer origem.
* A exportação cobre todas as origens desde já: um term acrescentado depois vale sem digitar o `export` de novo.
* O `router ospf6` não tem `export`.
* Uma rota estática pode levar tag: `<prefixo> next-hop <destino> tag <n>` no `router static`, e `from tag <n>` casa com ela. É o jeito de marcar uma estática para um `export` ou para uma condição.

# Na tabela de encaminhamento: `fib-policy`

No `[edit]`, uma política por protocolo decide o que entra na tabela de encaminhamento, depois que o protocolo escolheu a rota:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Comando | O que faz |
|---------|-----------|
| `fib-policy bgp\|ospf\|isis\|static <política>` | Rota que a política rejeita não é instalada: o protocolo continua com ela, mas o tráfego não a segue. `set src <endereço>` dá à rota instalada o endereço de origem. |
| `no fib-policy <protocolo> <política>` | Desfaz.   |

* É assim que se filtra o que o OSPF e o IS-IS instalam: o roteamento não tem filtro de entrada dentro desses protocolos.
* Vale para IPv4 e IPv6.
* Uma `fib-policy` só aceita `set src`, e nada que só o BGP tem.

# O default do OSPF e do IS-IS

| Comando | Onde | O que faz |
|---------|------|-----------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <política>` | `router ospf` | Sem `always`, origina a default enquanto houver uma rota que a política aceita, entre as que o OSPF redistribui. Com `always`, sempre, com os `set` da política. |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <política>` | `router isis <nome>` | A política é aplicada à própria rota default: aceita, a default é originada com os `set` dela; rejeitada, não é. |

Aqui o protocolo escolhe as rotas que olha, e `from protocol` é recusado.


:::warning
Numa exportação para OSPF ou IS-IS, um term que fala de algo que só o BGP tem (community, AS-path, preferência local, próximo salto) é recusado. A lista completa está em [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa).

:::

# Como saber se deu certo

`show policy` mostra `ospf export`, `fib-policy static` ou `ospf default-information` na linha `applied:` da política.

# Ver também

* [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) — a página que reúne este assunto
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — o OSPF e o IS-IS
