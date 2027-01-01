# Comandos do modo de configuração

Esta página lista o que você pode digitar no modo de configuração (`prisma# [edit]`). Use como mapa: cada linha diz o que o comando faz e, quando o bloco é grande, qual página o detalha.


:::info
**Em poucas palavras:** cada bloco (`nat`, `interface`, `router ...`, `system`...) é um nível onde você entra. Os comandos de trabalho (`commit`, `rollback`, `show`, `ping`, `top`, `up`, `replace`) valem em qualquer nível.

:::

# Exemplo comentado

```
configure
 interface tun0
  tunnel mode wireguard
  ...
  exit
 commit
```

Você entra em configuração, abre o bloco de uma interface de túnel, digita as linhas, sai do bloco com `exit` e aplica com `commit`.

# NAT, interfaces e túneis

| Comando | O que faz |
|---------|-----------|
| `nat`   | entra na hierarquia de NAT; dentro dela, `cgnat` guarda pools, logging, timeouts e a memória do CGNAT, e `nat64` guarda os pools NAT64 |
| `interface <nome>` | entra na configuração de uma interface, ou cria uma sub-interface, um loopback ou um bundle LACP |

| Bloco | Página |
|-------|--------|
| `interface tun<n>`: túneis GRE e IPIP: modo, pontas, tabela de baixo | [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) |
| `interface tun<n>` com `tunnel mode wireguard`: túnel cifrado: chaves, peer, keepalive | [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox) |
| `interface tun<n>` com `tunnel mode ipsec`: túnel IKEv2 para outros fabricantes: chaves, certificados, propostas | [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW) |

# SD-WAN

| Bloco | Página |
|-------|--------|
| `router bgp` com `bgp listen range`: hub e filiais do SD-WAN, BFD, dois hubs e a política contra vazamento | [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) |
| `quality` em `interface tun<n>`: mede perda, latência e jitter e rebaixa o caminho ruim no BGP | [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) |
| `traffic-steering`: manda por um túnel escolhido o tráfego de um prefixo ou de uma marca DSCP, e volta para a tabela de roteamento quando o túnel não pode levá-lo | [SD-WAN: desvio de tráfego por prefixo e DSCP](/s/wiki/doc/sd-wan-desvio-de-trafego-por-prefixo-e-dscp-HOMi2r7wC8) |

# Roteamento e política

| Comando | O que faz |
|---------|-----------|
| `router static` | entra no bloco das rotas estáticas |
| `router bgp <AS>` / `router ospf [vrf <nome>]` / `router ospf6` / `router isis <nome>` | protocolos de roteamento (FRR) |
| `rpki`  | validação de origem: os caches que esta caixa consulta |
| `bfd`   | detecção de falha em fração de segundo: sessões e perfis; quem usa diz `bfd` na própria declaração (um vizinho BGP, uma rota estática) |
| `fib-policy bgp\|ospf\|isis\|static <política>` | quais rotas de um protocolo vão para a tabela de encaminhamento, por uma `policy-statement` |
| `policy-options` | política de roteamento no formato do Junos: listas de prefixos, comunidades, AS-path e `policy-statement` |
| `ip prefix-list <nome> ...` / `ipv6 prefix-list <nome> ...` | uma lista de prefixos, na sintaxe do FRR, para casar em route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | as listas que uma route-map consulta |

# Sistema, assinantes e acesso à caixa

| Comando | O que faz |
|---------|-----------|
| `system` | a máquina: `dataplane` (a placa entregue ao dataplane), `cpu` (núcleos por papel), `memory` (memória por papel), `hardware` (ajustes dos drivers das placas), `logging` (para onde vai o registro de eventos) e `management` (a VRF da gerência) |
| `pppoe` | assinantes PPPoE: interfaces de acesso, endereços, limites |
| `aaa`   | autenticação e contabilização: os servidores RADIUS, em `radius` |
| `hostname <nome>` / `no hostname` | o nome da caixa: o do Linux, o do FRR e o `sysName` do SNMP, e o que o prompt mostra |
| `dns server <endereço>` / `no dns server <endereço>` | os resolvedores que a caixa consulta, até três |
| `ssh ...` | daemon SSH |
| `user <nome>` | uma conta que pode logar |
| `snmp ...` | agente SNMP, somente leitura por construção |
| `snmp-user <nome>` | um usuário SNMPv3 |
| `api ...` | a API de gerência (gRPC, TLS mútuo), desligada por padrão |

# Comandos de trabalho, em qualquer nível

| Comando | O que faz |
|---------|-----------|
| `commit ...` | aplica a candidata; vale em qualquer nível |
| `rollback <0-19>` | carrega uma revisão commitada na candidata |
| `show ...` | exibe informação |
| `ping` / `traceroute` / `mtr <host>` | as mesmas sondas do modo operacional, em qualquer nível |
| `top` / `up [<n>]` | anda na hierarquia sem sair do modo de configuração |
| `replace pattern <regex> with <substituto> [upto <n>] [\| compare]` | troca uma expressão regular em toda a candidata, ou só no nível em que você está (ver [replace pattern](/s/wiki/doc/replace-pattern-trocar-um-texto-em-muitas-linhas-WGLZXAMygs)) |
| `rename <caminho> <nome> to <nome-novo>` | renomeia um pool, uma prefix-list, uma route-map, um peer-group ou uma interface criada pela configuração, e tudo o que aponta para ele (ver [rename](/s/wiki/doc/rename-renomear-e-seguir-as-referencias-QMVyX5QzyW)) |
| `exit`  | sai do nível atual; no topo, sai do modo de configuração |

# Próximo passo

[Declarações que mudaram de lugar](/s/wiki/doc/declaracoes-que-mudaram-de-lugar-VhZy0ad9iO), se você vem de uma versão antiga.
