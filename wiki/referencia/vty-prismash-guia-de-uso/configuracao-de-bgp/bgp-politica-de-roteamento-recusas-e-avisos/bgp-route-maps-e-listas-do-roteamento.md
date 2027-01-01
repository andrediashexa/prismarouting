# BGP: route-maps e listas do roteamento

`policy-options` é o jeito recomendado de escrever política, mas não o único: as route-maps e as listas do próprio roteamento continuam aceitas. Esta página mostra o que o `prismash` confere nelas.


:::info
**Em poucas palavras:** um vizinho usa `neighbor <vizinho> route-map <nome> in|out` e `neighbor <vizinho> prefix-list <nome> in|out`. As listas e as route-maps são digitadas no topo do modo de configuração. O que não está nas tabelas abaixo também chega ao roteamento, marcado com `<- not checked`.

:::

# Um exemplo comentado

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

* `route-map RM-TRANSITO-IN deny 5` é uma cláusula: com `match rpki invalid`, descarta as rotas inválidas.
* `route-map RM-TRANSITO-IN permit 10`, sem `match`, deixa passar todo o resto.
* `neighbor ... route-map RM-TRANSITO-IN in` aplica na entrada do vizinho.

(Mais sobre o RPKI em [BGP: validação de origem (RPKI)](/s/wiki/doc/bgp-validacao-de-origem-rpki-efxFo67xJV).)

# As listas e as route-maps

Digitadas no topo do modo de configuração:

| Comando | O que cria |
|---------|------------|
| `ip prefix-list <nome> ...` e `ipv6 prefix-list <nome> ...` | Uma lista de prefixos, com `permit`/`deny` e faixa `ge`/`le`. |
| `bgp as-path access-list <nome> ...` | Uma lista de expressões de AS-path. |
| `bgp community-list <nome> ...` e `bgp large-community-list <nome> ...` | Uma lista de communities ou de large communities. |
| `route-map <nome> permit\|deny <seq>` | Uma cláusula de route-map. Entra nela. |

# Dentro de uma cláusula: `match`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `match ip address prefix-list` | `<lista>` | Rotas IPv4 cujo prefixo está na lista. |
| `match ip next-hop prefix-list` | `<lista>` | Rotas IPv4 cujo próximo salto está na lista. |
| `match ipv6 address prefix-list` | `<lista>` | Rotas IPv6 cujo prefixo está na lista. |
| `match rpki` | `valid`, `invalid` ou `notfound` | Pelo estado da validação de origem. |
| `match as-path` | `<lista>` | Pelo AS-path. |
| `match community` e `match large-community` | `<lista>` | Pelas communities. |
| `match metric` | `<0-4294967295>` | Pelo MED. |
| `match peer` | `<vizinho>` | Pelo vizinho que mandou a rota. |

# Dentro de uma cláusula: `set` e controle

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `set local-preference` | `<0-4294967295>` | Qual caminho esta caixa prefere; maior ganha. |
| `set metric` | `<valor>`, `+`/`-` valor, `rtt`, `+rtt`, `-rtt`, `igp` ou `aigp` | O MED enviado, substituído ou ajustado. |
| `set community` e `set large-community` | `<AS:NN> [additive]` | As communities levadas. `additive` mantém as que já estavam. |
| `set next-hop` | `<A.B.C.D>` | O próximo salto anunciado. |
| `set as-path prepend` e `set as-path exclude` | `<asn> [<asn> ...]` | Alonga o caminho, ou tira ASs dele. |
| `set weight` | `<0-4294967295>` | A preferência local desta caixa, nunca anunciada. |
| `set origin` | `igp`, `egp` ou `incomplete` | O atributo de origem. |
| `call`  | `<route-map>` | Roda outra route-map antes de decidir. |
| `on-match next` ou `on-match goto <seq>` |           | O que fazer quando a cláusula casa. |
| `description` | `<texto>` | Para que serve a cláusula. |

Os detalhes (a ordem das cláusulas, o que é recusado, a faixa `ge`/`le`, as expressões de AS-path) estão em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).


:::warning
Uma route-map citada num vizinho e nunca definida é recusada: o roteamento negaria tudo em silêncio. Veja [BGP: o que é recusado antes do roteamento](/s/wiki/doc/bgp-o-que-e-recusado-antes-do-roteamento-jckVLsnrky).

:::

# Ver também

* [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) — a página que reúne este assunto
