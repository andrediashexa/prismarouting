# policy-options: rechazos al aplicar la política

Esta página lista lo que se rechaza **en el prompt** cuando una política, bien escrita, no cabe en el lugar donde usted la aplicó: un `set` que ese lugar no usa, una combinación que no tiene sentido, un `vrf-import` equivocado. No se guarda nada en la candidata.


:::info
**En pocas palabras:** cada lugar acepta solo algunos `set`. El mensaje indica el lugar (`import`, `export`, `network`...) y, debajo, una línea por cada term culpable o lo que acepta ese lugar.

:::

# Un ejemplo

Una política con `set next-hop self` aplicada como `import`:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
 exit-address-family
 exit
```

Si `DO-TRANSITO` tiene un term con `set next-hop self`, el equipo responde `this policy cannot be applied as import; nothing staged`, con una línea por cada term culpable. `set next-hop self` es para `export`; en un `import`, use `set next-hop peer-address`.

# Vecino BGP y el lugar de cada `set`

| Usted escribió | El equipo dice |
|----------------|----------------|
| `neighbor ... import [ A A ]` o dos nombres sin corchetes | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `neighbor ... import` o `export` de una política que no existe, o `export` en un IGP | `no policy-statement named <nombre>` |
| `set next-hop self` en una política aplicada como `import`, `set next-hop peer-address` como `export`, `set metric-type` fuera de un `export` hacia OSPF | `this policy cannot be applied as import; nothing staged` (o `export`), con una línea por cada term culpable |
| `set src` en una política aplicada fuera de una `fib-policy` | `cannot be applied on network; nothing staged` (o donde sea), y debajo `set src is for a fib-policy` |
| En una `fib-policy`, un `set` que no es `src`; en una `table-policy`, uno que no es `metric` ni `next-hop`; en una `suppress-policy` o en un `advertise`, cualquier `set` | `set <acción> does nothing on <dónde>`, con lo que acepta ese lugar |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, o uno de los comandos nuevos escrito a medias | `not how this statement is typed; nothing staged`, y debajo la forma correcta |
| `from protocol` en una política del `default-information` | `from protocol has nothing to match on ospf default-information` (o `isis`) |

Un term con lo que solo existe en BGP, exportado a OSPF o IS-IS, también se rechaza: vea [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6).

# Entre VRFs: `vrf-import`

| Usted escribió | El equipo dice |
|----------------|----------------|
| `vrf-import prisma-bp ...`, o un `vrf-import` dentro de `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (o `into it`) |
| `vrf-import red` dentro de `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` fuera de `address-family ipv4 unicast` o `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` en una familia que ya importa por la política A, o `vrf-import <vrf>` sin política | `this address family imports through policy A`, y debajo la forma correcta |
| `set next-hop` o `set extended-community` en una política de `vrf-import`; `from neighbor` en ella | `set next-hop does nothing on vrf-import` (o la acción que sea), con lo que acepta; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` de una importación que la familia no tiene | `nothing removed`, y debajo `this address family does not import <vrf>` |
| `from source-vrf` en una política aplicada fuera de un `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |

# Próximo paso

* [policy-options: rechazos en el commit](/s/wiki-es/doc/policy-options-rechazos-en-el-commit-YjWghg5bCN)
