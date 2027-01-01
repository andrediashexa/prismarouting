# policy-options: set, then e no

Esta página lista o que um term muda na rota (`set`), como ele encerra a avaliação (`then`) e como desfazer cada parte (`no`).


:::info
**Em poucas palavras:** mudar a rota é sempre `set`, e os `set` só valem quando o term casa. O `then` só diz o fim: `accept`, `reject`, `next term` ou `next policy`. Diferente do Junos, `then local-preference 200` é recusado.

:::

# Um exemplo comentado

```
policy-options
 policy-statement DO-TRANSITO
  term preferido
   from prefix-list CLIENTES
   set local-preference 200
   set community add MARCA
   then accept
   exit
  term resto
   then next policy
   exit
  exit
 exit
```


1. `term preferido`: a rota da lista recebe preferência local 200 e a community `MARCA`, é aceita, e nenhum term seguinte é lido.
2. `term resto`: sem `from`, casa todo o resto; `then next policy` passa a rota para a próxima política da cadeia (ou, sozinha, para o padrão do lugar).

# `set`: atributos do BGP

| Ação | Argumento | O que faz |
|------|-----------|-----------|
| `set local-preference` | `<0-4294967295>`, `+<n>` ou `-<n>` | A preferência local do BGP, ou somada ou subtraída da que a rota tem. |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` ou `igp` | O MED do BGP. `igp` usa a métrica do IGP até o próximo salto. |
| `set weight` | `<0-65535>` | O peso, que só vale nesta caixa e pesa antes da preferência local. |
| `set origin` | `igp`, `egp` ou `incomplete` | O atributo origin. |

# `set`: communities e AS-path

| Ação | Argumento | O que faz |
|------|-----------|-----------|
| `set community` | `add <nome>` | Acrescenta as communities do conjunto às que a rota já tem. |
| `set community` | `set <nome>` | Troca as communities da rota pelas do conjunto. |
| `set community` | `delete <nome>` | Tira da rota as communities do conjunto. |
| `set large-community` | `add`, `set` ou `delete` `<nome>` | Acrescenta, troca ou tira as large communities do conjunto. |
| `set extended-community` | `add` ou `set` `<nome>` | Acrescenta ou troca as extended communities do conjunto. Não há `delete`: o roteamento não sabe tirar extended communities por lista. |
| `set as-path-prepend` | `<asn>...` | Prepende esses ASNs, na ordem digitada. |
| `set as-path-prepend` | `last-as <1-10>` | Repete o primeiro AS do caminho (o do vizinho) essa quantidade de vezes. |
| `set as-path` | `remove-private` | Tira do AS-path todo AS privado (64512 a 65534 e 4200000000 a 4294967294), onde quer que esteja, inclusive o do próprio vizinho. |

# `set`: métrica, tag e próximo salto

| Ação | Argumento | O que faz |
|------|-----------|-----------|
| `set metric` | `<0-4294967295>` | A métrica: o MED no BGP, o custo no OSPF e no IS-IS. |
| `set metric-type` | `1` ou `2` | O tipo da rota externa no OSPF. Só num `export` para o OSPF ou no `default-information` do OSPF. |
| `set tag` | `<0-4294967295>` | A tag da rota. |
| `set next-hop` | `<endereço>` | O próximo salto no BGP, IPv4 ou IPv6. |
| `set next-hop` | `self`    | Num `export`, anuncia esta caixa como próximo salto. |
| `set next-hop` | `peer-address` | Num `import`, usa o endereço do vizinho como próximo salto. |
| `set next-hop` | `discard` | Descarta o tráfego para o prefixo. Veja abaixo. |
| `set src` | `<endereço>` | O endereço de origem que a rota instalada leva no Linux, para o que a própria caixa envia por ela. Só numa `fib-policy`. Um term com `set src` IPv4 vale só para rotas IPv4, como se tivesse `from family inet` (e o mesmo para IPv6). |

`**set next-hop discard**` **(RTBH).** É o blackhole disparado remotamente: um vizinho marca um prefixo e o tráfego para ele é jogado fora. O próximo salto vira 192.0.2.1 (ou 100::1 no IPv6), que a caixa resolve para um blackhole.


:::warning
Num vizinho eBGP direto, `set next-hop discard` precisa de `neighbor <vizinho> disable-connected-check`. Sem isso o roteamento não resolve esse próximo salto, a rota não é instalada e o tráfego segue a rota menos específica. O `commit` recusa e diz a linha que falta.

:::

Os `set` só são aplicados quando o term casa.

# `then`: como o term termina

| Comando | O que faz |
|---------|-----------|
| `then accept` | Aceita a rota, com os `set` do term, e **para** a avaliação. |
| `then reject` | Rejeita a rota e para a avaliação. |
| `then next term` | Aplica os `set` e segue para o próximo term. |
| `then next policy` | Aplica os `set` e passa a rota para a próxima política da cadeia. Numa política sozinha, vale o padrão de onde ela é aplicada. |
| sem `then` | O mesmo que `then next term`. |

* Um term tem um `then` só: digitar outro substitui o anterior.
* Mudar a rota é sempre `set`. Diferente do Junos, `then` não leva ação: `then local-preference 200` é recusado, e a forma certa é `set local-preference 200` com `then accept`.

# `no` dentro do term

| Comando | O que faz |
|---------|-----------|
| `no from <condição>` | Tira aquela condição. |
| `no set <ação>` | Tira aquela ação. |
| `no then <como>` | Tira o `then`, e o term volta a seguir para o próximo. |

O `no` leva a declaração inteira, como foi digitada: `no from prefix-list CLIENTES`, não `no from`.

# Próximo passo

* [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) — pôr a política para funcionar
