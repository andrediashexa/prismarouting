# BGP: ler a sessão quando algo está errado

Esta página mostra o que digitar quando uma sessão BGP não está fazendo o que devia, e como ler cada resposta. É para o NOC durante um incidente.


:::info
**Em poucas palavras:** `show bgp summary` diz as sessões **e** se os prefixos chegaram ao encaminhamento. `received-routes` só funciona com `soft-reconfiguration inbound`. Se a resposta for `FRR is not answering`, o problema é o plano de controle da **sua** caixa, não o vizinho.

:::

# `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

**A última linha é a que existe só aqui.** Uma sessão Established carregando 412 prefixos responde **outra** pergunta. Quem encaminha é a tabela do dataplane, e um prefixo que o roteamento tem e o dataplane não recebeu não move pacote nenhum. Quando os dois discordam:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

A contagem é do total, não por sessão. A tabela de encaminhamento não guarda por qual sessão a rota chegou, e um número por vizinho ali não se sustentaria.

Num hub, as sessões aceitas de uma faixa de escuta vêm marcadas com `*`, e uma linha a mais as conta contra o limite:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

# O que o vizinho mandou: `received-routes`

| Comando | O que mostra |
|---------|--------------|
| `show bgp neighbor <endereço> received-routes` | O que o vizinho mandou **antes** da política de entrada. Só existe com `soft-reconfiguration inbound`. |
| `show bgp neighbor <endereço> routes` | O que sobreviveu à política de entrada, que a caixa sempre tem. |

Sem `soft-reconfiguration inbound`, a tabela de `received-routes` sairia vazia de qualquer jeito. "Não recebi rota" e "não estou guardando" são respostas diferentes durante um incidente, por isso a caixa recusa e explica:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <endereço> soft in` recusa pelo mesmo motivo, e oferece a saída que sempre funciona: reiniciar a sessão e pegar as rotas de novo.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

As duas recusas cabem na largura do console (79 colunas), também com um vizinho IPv6: o veredito **começa pelo endereço**, sem a palavra `neighbour` na frente, para não passar da tela.

# Quando quem não responde é o roteamento

São **três** respostas, não duas. "O vizinho não guarda" é uma leitura da configuração em vigor; numa caixa cujo roteamento não responde, não há leitura nenhuma. Dizer ali que falta o `soft-reconfiguration inbound` mandaria você acrescentar uma linha que a caixa talvez já tenha, para um daemon que não está de pé.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

O `clear bgp <endereço> soft in` responde do mesmo jeito, e acrescenta: `**clear bgp**` **sozinho também não resolveria**, porque quem segura a sessão é justamente o roteamento que está calado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

O veredito dessas duas não carrega o endereço do vizinho, que vai na linha de baixo, para a primeira linha caber na tela também com IPv6.


:::warning
Uma tabela vazia numa caixa dessas é o plano de controle da **sua** caixa fora do ar, e não o vizinho sem mandar rota. Comece por `systemctl status frr` e pelo journal dele.

:::

# Próximo passo

* [BGP: clear e manutenção sem derrubar tráfego](/s/wiki/doc/bgp-clear-e-manutencao-sem-derrubar-trafego-MCPCMFSZf6)
