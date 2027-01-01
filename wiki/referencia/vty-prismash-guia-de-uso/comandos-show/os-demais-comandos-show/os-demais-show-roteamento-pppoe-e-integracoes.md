# Os demais show: roteamento, PPPoE e integrações

Esta página lista os `show` de roteamento, de PPPoE e os que entregam arquivos para outros sistemas (RADIUS, NMS, Zabbix). Use para conferir sessões e rotas, e para pegar o dicionário, a MIB ou o template.


:::info
**Em poucas palavras:** `show route`, `show bgp summary`, `show ospf` e `show isis` respondem pelo que **encaminha**. `show ip ...` e o resto de `show bgp ...` são repassados ao FRR. Os `show pppoe` mostram as sessões dos assinantes e a trilha de quem teve qual endereço.

:::

# Exemplo

```
prisma> show bfd peers
```

Mostra cada sessão BFD em duas linhas: onde roda, o estado, há quanto tempo, o intervalo, o tempo de detecção, o diagnóstico e quantas vezes caiu. É o comando para "a sessão BFD caiu?".

O **BFD** é um teste rápido de enlace entre dois roteadores: derruba a sessão de roteamento em frações de segundo quando o caminho falha.

# Rotas e protocolos

| Comando | Mostra |
|---------|--------|
| `show route [verbose] [<prefixo>]` | A tabela que encaminha. Ver [show route](/s/wiki/doc/show-route-a-tabela-que-encaminha-L2wSG2aCfK) |
| `show bgp summary` | Uma linha por sessão BGP, com o que chegou à tabela que encaminha |
| `show bgp neighbor <vizinho>` | Uma sessão em detalhe; com `received-routes`, o que o vizinho mandou antes da política de entrada |
| `show bgp ...` | O restante do BGP (repassado ao FRR) |
| `show ospf neighbor`, `show ospf interface` | As adjacências OSPF e o que cada interface acredita; `show ip ospf ...` chega ao mesmo lugar |
| `show isis adjacency`, `show isis interface` | O mesmo para o IS-IS |
| `show bfd peers` | Cada sessão BFD em duas linhas: onde roda, o estado, há quanto tempo, o intervalo, o tempo de detecção, o diagnóstico e quantas vezes caiu |
| `show bfd peer <endereço>` | As sessões com aquele vizinho em detalhe: os timers dos dois lados, o eco, os pacotes e as contagens de subida e queda |
| `show policy [<política> \| route <prefixo> [vrf <nome>]]` | As políticas de roteamento, os terms de cada uma e onde estão aplicadas. Com o nome, a política inteira e quantas rotas cada term casou em cada lugar onde ela está aplicada. Com `route`, qual política decidiu uma rota em cada lugar por onde ela passou |
| `show ip ...` | Informação de IP (repassado ao FRR) |
| `show ip interface` | As interfaces como o FRR as enxerga |

BGP, OSPF e IS-IS estão explicados em [show bgp, ospf e isis](/s/wiki/doc/show-bgp-ospf-e-isis-a-adjacencia-e-o-que-chegou-a-encaminhar-5i1cSGx8fh).

# NAT64

| Comando | Mostra |
|---------|--------|
| `show nat64 pool`, `show nat64 subscriber <endereço-IPv6>`, `show nat64 translation <endereço-público> <porta>` | As perguntas do `show cgnat`, só para o NAT64. Ver [show cgnat](/s/wiki/doc/show-cgnat-as-perguntas-do-cgnat-k91qbh2XA2) |

# PPPoE

| Comando | Mostra |
|---------|--------|
| `show pppoe sessions` | Uma linha por sessão PPPoE: id, usuário, endereço, limite de banda, há quanto tempo |
| `show pppoe session <id>` | Uma sessão inteira: MAC, tráfego, limite e os contadores dos policers |
| `show pppoe summary` | O plano de controle PPPoE, as contagens de sessão, a trilha de sessões e o estado de cada servidor RADIUS |
| `show pppoe history [user <nome>] [address <endereço>] [session <id>] [at <tempo> \| since <tempo>] [last <n>]` | A trilha de sessões: quem teve qual endereço interno, de quando a quando. `show pppoe history verify` confere o encadeamento de hashes dela |

# Arquivos para outros sistemas

| Comando | Mostra |
|---------|--------|
| `show aaa radius dictionary` | O dicionário RADIUS do Prisma Routing (vendor 67033), para instalar no servidor RADIUS |
| `show snmp mib` | A PRISMA-ROUTING-MIB, com o número de empresa que esta caixa serve, para carregar no NMS |
| `show snmp zabbix-template` | O template do Zabbix 7.0 para esta caixa, com o número de empresa preenchido, para importar |

# Registro de eventos

| Comando | Mostra |
|---------|--------|
| `show log [last <n>] [since <tempo>] [severity <nível>] [source <origem>] [kind <tipo>]` | **O que aconteceu na caixa**, o mais novo por último: commits, rollbacks, `commit confirmed` vencido, atualização, reboot e reinício pedidos (por quem e de onde), cada partida do dataplane e do roteamento com a causa, e o que a caixa vê acontecer: enlaces, módulos, sessões BGP e BFD, pool esgotado, coletor de log, logins. Ver [show log](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) |
| `show logging` | A configuração de log de cada daemon de roteamento, como o FRR a informa. Não é o que aconteceu; isso é `show log` |

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
