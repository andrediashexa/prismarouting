# BGP: comandos do router bgp e do vizinho

Esta página é a lista de consulta do que o `prismash` **confere** no BGP: o bloco `router bgp`, a família de endereço e cada vizinho. Use para saber onde vai cada sentença.


:::info
**Em poucas palavras:** algumas sentenças vão no `router bgp` (identidade, vizinhos, temporizadores); outras, dentro de `address-family` (o que cada sessão carrega e anuncia). O que não está nestas tabelas também é repassado ao roteamento, mas sai marcado com `<- not checked`.

:::

# Um exemplo com os dois níveis

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```

`bgp router-id` e `remote-as` ficam no `router bgp`; `activate` e `network` ficam na família de endereço.

# O bloco `router bgp`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `bgp router-id` | `<A.B.C.D>` | O identificador desta caixa no BGP. |
| `bgp log-neighbor-changes` |           | Registra toda mudança de estado de sessão. |
| `bgp graceful-shutdown` |           | Escoa o tráfego antes de uma manutenção (RFC 8326). Veja [BGP: clear e manutenção sem derrubar tráfego](/s/wiki/doc/bgp-clear-e-manutencao-sem-derrubar-trafego-MCPCMFSZf6). |
| `bgp default ipv4-unicast` |           | Ativa IPv4 unicast em todo vizinho sem precisar de `activate`. |
| `bgp bestpath as-path multipath-relax` |           | Trata como iguais caminhos de mesmo comprimento vindos de AS diferentes. |
| `neighbor <vizinho> ...` |           | Uma sessão. Veja a tabela do vizinho, abaixo. |
| `address-family ipv4 unicast` ou `ipv6 unicast` |           | Entra na família de endereço. Sai-se com `exit-address-family` ou `exit`. |
| `network` | `<prefixo> [policy <política>]` | Um prefixo que esta caixa origina. Só é anunciado se estiver na tabela de rotas. |
| `aggregate-address` | `<prefixo> [summary-only] [policy <política>] [suppress-policy <política>]` | Uma rota que resume as mais específicas que ela cobre. |
| `table-policy` | `<política>` | Quais das melhores rotas do BGP vão para a tabela de encaminhamento. |
| `redistribute` | `connected`, `static`, `ospf` ou `isis` | Injeta no BGP rotas de outra origem. |

# A família de endereço

No nível de `address-family` valem `neighbor` (a lista por família, abaixo), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` e as saídas `exit-address-family` e `exit`.

As formas com política, e o `vrf-import` entre VRFs, estão em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

# O vizinho

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `remote-as` | `<1-4294967295>`, `internal` ou `external` | O AS do outro lado; é isto que cria a sessão. `internal` é o seu próprio AS, `external` qualquer outro. |
| `description` | `<texto>` | Para que serve a sessão, para quem ler depois. |
| `password` | `<texto>` | Senha MD5 da sessão. Nunca é impressa de volta. |
| `update-source` | `<endereço>` ou `<interface>` | De onde a sessão sai. |
| `ebgp-multihop` | `<1-255>` | Saltos até um vizinho que não está numa rede conectada. |
| `timers` | `<keepalive> <hold>` | Temporizadores da sessão. |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | Derruba a sessão acima desse número de prefixos. |
| `next-hop-self` |           | Anuncia esta caixa como próximo salto. |
| `bfd`   | `[profile <nome>]` | Acompanha a sessão por BFD, para a falha ser detectada em milissegundos e não em minutos. Com `profile`, nos tempos daquele perfil (veja [BFD](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m), seção BFD). |
| `shutdown` |           | Segura a sessão derrubada, mantendo a configuração. |
| `peer-group` | `<nome>`  | Põe o vizinho num peer group. |
| `capability extended-nexthop` |           | Rotas IPv4 por cima de uma sessão IPv6. É o que uma sessão sem endereço no enlace usa. |

## O vizinho dentro da família de endereço

Dentro de `address-family`, o mesmo vizinho entende:

| Comando | O que faz, ou onde ver mais |
|---------|-----------------------------|
| `activate` | Faz a sessão carregar esta família. |
| `route-map`, `prefix-list` | [BGP: route-maps e listas do roteamento](/s/wiki/doc/bgp-route-maps-e-listas-do-roteamento-lWsFWPBkOH) |
| `soft-reconfiguration inbound` | Guarda o que o vizinho mandou antes da política. Veja [BGP: ler a sessão quando algo está errado](/s/wiki/doc/bgp-ler-a-sessao-quando-algo-esta-errado-IexLNQLP73). |
| `remove-private-AS` | Tira os AS privados do caminho anunciado. |
| `default-originate`, `advertise` | [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE). Na configuração em vigor, o `advertise` aparece como `advertise-map`, a forma em que o roteamento o guarda. |
| `maximum-prefix`, `next-hop-self` | Aparecem nas duas listas de propósito: valem por família, e o roteamento aceita os dois lugares. |

# O que sai marcado `<- not checked`

Essas tabelas são o que o `prismash` **confere**. O BGP do roteamento entende muito mais, e o que não está aqui é repassado sem leitura. Isso é legítimo, e é por isso que sai marcado com `<- not checked` no `show this` e no `show configuration`.

Repare que `soft-reconfiguration inbound` está na lista da família de endereço e não na de cima: digitada direto dentro de `router bgp`, ela sai marcada.

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a visão geral
