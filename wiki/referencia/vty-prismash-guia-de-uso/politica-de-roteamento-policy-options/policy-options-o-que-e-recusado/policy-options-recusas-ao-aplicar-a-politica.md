# policy-options: recusas ao aplicar a política

Esta página lista o que é recusado **no prompt** quando uma política, bem escrita, não cabe no lugar onde você a aplicou: um `set` que aquele lugar não usa, uma combinação que não faz sentido, um `vrf-import` errado. Nada é guardado na candidata.


:::info
**Em poucas palavras:** cada lugar aceita só alguns `set`. A mensagem diz o lugar (`import`, `export`, `network`...) e, embaixo, uma linha por term culpado ou o que aquele lugar aceita.

:::

# Um exemplo

Uma política com `set next-hop self` aplicada como `import`:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
 exit-address-family
 exit
```

Se `DO-TRANSITO` tem um term com `set next-hop self`, a caixa responde `this policy cannot be applied as import; nothing staged`, com uma linha por term culpado. `set next-hop self` é para `export`; num `import`, use `set next-hop peer-address`.

# Vizinho BGP e o lugar de cada `set`

| Você digitou | A caixa diz |
|--------------|-------------|
| `neighbor ... import [ A A ]` ou dois nomes sem colchetes | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `neighbor ... import` ou `export` de uma política que não existe, ou `export` num IGP | `no policy-statement named <nome>` |
| `set next-hop self` numa política aplicada como `import`, `set next-hop peer-address` como `export`, `set metric-type` fora de um `export` para o OSPF | `this policy cannot be applied as import; nothing staged` (ou `export`), com uma linha por term culpado |
| `set src` numa política aplicada fora de uma `fib-policy` | `cannot be applied on network; nothing staged` (ou onde for), e embaixo `set src is for a fib-policy` |
| Numa `fib-policy`, um `set` que não é `src`; numa `table-policy`, um que não é `metric` nem `next-hop`; numa `suppress-policy` ou num `advertise`, qualquer `set` | `set <ação> does nothing on <onde>`, com o que aquele lugar aceita |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, ou um dos comandos novos digitado pela metade | `not how this statement is typed; nothing staged`, e embaixo a forma certa |
| `from protocol` numa política do `default-information` | `from protocol has nothing to match on ospf default-information` (ou `isis`) |

Um term com o que só existe no BGP, exportado para OSPF ou IS-IS, também é recusado: veja [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa).

# Entre VRFs: `vrf-import`

| Você digitou | A caixa diz |
|--------------|-------------|
| `vrf-import prisma-bp ...`, ou um `vrf-import` dentro do `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (ou `into it`) |
| `vrf-import red` dentro do `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` fora de `address-family ipv4 unicast` ou `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` numa família que já importa pela política A, ou `vrf-import <vrf>` sem política | `this address family imports through policy A`, e embaixo a forma certa |
| `set next-hop` ou `set extended-community` numa política de `vrf-import`; `from neighbor` nela | `set next-hop does nothing on vrf-import` (ou a ação que for), com o que ela aceita; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` de uma importação que a família não tem | `nothing removed`, e embaixo `this address family does not import <vrf>` |
| `from source-vrf` numa política aplicada fora de um `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |

# Próximo passo

* [policy-options: recusas no commit](/s/wiki/doc/policy-options-recusas-no-commit-Aw6abs6llf)
