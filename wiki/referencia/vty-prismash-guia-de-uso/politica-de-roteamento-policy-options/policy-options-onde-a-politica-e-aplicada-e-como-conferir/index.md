# policy-options: onde a política é aplicada e como conferir

Uma política escrita não faz nada até ser aplicada em algum lugar. Esta página mostra todos os lugares onde uma política pode ser usada e as ferramentas para conferir o que ela faz antes e depois do `commit`. Ela faz parte de [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).


:::info
**Em poucas palavras:** o uso mais comum é `import` e `export` num vizinho BGP. A mesma política também serve para exportar para OSPF e IS-IS, filtrar o que é instalado (`fib-policy`) e passar rotas entre VRFs (`vrf-import`). Para conferir: `show policy` diz onde ela está aplicada, `test policy` simula, `show policy route` explica uma rota que a caixa tem.

:::

# Um exemplo completo

Aplicar duas políticas num vizinho BGP e conferir:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

O `import` filtra o que chega do vizinho; o `export`, o que se anuncia para ele. Depois do `commit`, `show policy` confirma onde cada política está valendo.

# Os lugares onde uma política se aplica

| Onde | Comando | Para quê |
|------|---------|----------|
| Vizinho BGP | `neighbor <vizinho> import\|export <política>` | Filtrar e alterar o que entra e o que sai da sessão |
| IGP  | `export <política>` em `router ospf` ou `router isis <nome>` | Escolher o que é redistribuído para o OSPF ou o IS-IS |
| BGP, além do vizinho | `default-originate`, `network`, `aggregate-address`, `advertise`, `table-policy` | Originar, agregar, anunciar sob condição, decidir o que é instalado |
| Tabela de encaminhamento | `fib-policy <protocolo> <política>` | Decidir o que de cada protocolo vai para o encaminhamento |
| Default do IGP | `default-information originate ... policy` | Decidir quando o OSPF ou o IS-IS originam a rota default |
| Entre VRFs | `vrf-import <vrf>\|default policy <política>` | Passar rotas de uma VRF para outra |

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [policy-options: aplicar no BGP](/s/wiki/doc/policy-options-aplicar-no-bgp-rBPicOJhHS) | `import`, `export`, cadeias, default, network, agregado, anúncio condicional e `table-policy` |
| [policy-options: aplicar no OSPF, no IS-IS e na FIB](/s/wiki/doc/policy-options-aplicar-no-ospf-no-is-is-e-na-fib-OF9VfX0YpN) | `export` para o IGP, `fib-policy` e o default do OSPF e do IS-IS |
| [policy-options: rotas entre VRFs (vrf-import)](/s/wiki/doc/policy-options-rotas-entre-vrfs-vrf-import-bJmo3wyNlj) | Importar rotas de outra VRF ou da tabela default |
| [policy-options: show policy e os contadores](/s/wiki/doc/policy-options-show-policy-e-os-contadores-I2SU3nvesW) | Onde a política está, e quantas rotas cada term casou |
| [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz) | O que a política faria com um prefixo, com uma rota descrita ou com uma rota da caixa |
| [policy-options: qual política decidiu esta rota](/s/wiki/doc/policy-options-qual-politica-decidiu-esta-rota-q4mq5rTB6j) | `show policy route`: cada lugar por onde uma rota passou |

# Ver também

* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a página que reúne este assunto
* [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa) — o que cada lugar não aceita
