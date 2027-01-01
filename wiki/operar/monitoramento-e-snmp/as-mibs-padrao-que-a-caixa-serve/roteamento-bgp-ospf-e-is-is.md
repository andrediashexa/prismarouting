# Roteamento: BGP, OSPF e IS-IS

Esta página mostra como as sessões de roteamento aparecem nas MIBs padrão e quais objetos vale alertar.


:::info
**Em poucas palavras:** desde a 0.142.0, BGP, OSPF, OSPFv3 e IS-IS são servidos pelos próprios daemons de roteamento. Alerte em `bgpPeerState` diferente de 6, `ospfNbrState` diferente de 8 e `isisISAdjState` diferente de 3. Para BGP IPv6, use a BGP4V2-MIB.

:::

# As MIBs de roteamento

A partir da versão 0.142.0, as sessões de roteamento aparecem nas MIBs padrão, servidas pelos próprios daemons que as rodam. O que a NMS lê é o estado do daemon, não uma cópia dele.

| MIB | OID | O que traz |
|-----|-----|------------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | cada vizinho: estado da sessão, AS remoto, updates, último erro |
| OSPF-MIB | `.1.3.6.1.2.1.14` | vizinhos e seus estados, interfaces, tamanho da LSDB |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | o mesmo, para o OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adjacências e circuitos |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | cada vizinho BGP, **IPv4 e IPv6** (inclusive os *unnumbered*, por link-local): estado, AS remoto, erros e contadores de prefixos por família. A partir da 0.144.5 |

Nada precisa ser configurado além do `snmp enabled yes`: o commit liga o vínculo dos daemons de roteamento com o agente.

# O que alertar

| Objeto | Alerte quando | Significa |
|--------|---------------|-----------|
| `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<endereço do vizinho>`) | diferente de 6 | sessão BGP fora de *established* |
| `ospfNbrState` | diferente de 8 | vizinho OSPF fora de *full* |
| `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) | diferente de 8 | vizinho OSPFv3 fora de *full* |
| `isisISAdjState` | diferente de 3 | adjacência IS-IS fora de *up* |
| `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<endereço>`, tipo 1 = IPv4, 2 = IPv6) | diferente de 6 | sessão BGP IPv6 (ou IPv4) fora de *established* |

Os quatro primeiros foram conferidos pelos testes do produto numa sessão real (o do OSPFv3 a partir da versão 0.142.1). A BGP4-MIB só conhece vizinhos IPv4; para um vizinho IPv6, use `bgp4V2PeerState`.

# O tamanho da tabela de rotas

A partir da versão 0.142.1, o tamanho da tabela de rotas também responde: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) conta as rotas IPv4 e IPv6. (`ipCidrRouteNumber`, a versão antiga só IPv4, não é respondido pelo net-snmp da caixa.)

Uma queda brusca nesse número é uma sessão que caiu levando as rotas junto.

A tabela em si fica de fora de propósito: com a tabela completa da internet são perto de um milhão de linhas, e uma NMS que a percorresse pesaria na caixa a cada consulta.

# Ao desligar o SNMP


:::info
**Ao desligar o SNMP**, os daemons de roteamento continuam procurando o agente até a próxima vez que o FRR (o software de roteamento) reiniciar. O FRR não permite desfazer esse vínculo com ele rodando, e o `commit` avisa isso. Nesse intervalo, o log do FRR registra uma tentativa de conexão a cada 15 segundos por daemon. Na próxima inicialização do FRR (um reboot, por exemplo), o vínculo sai.

:::

# Próximo passo

[NAT, VRRP e LACP](/s/wiki/doc/nat-vrrp-e-lacp-uy6M9J00B8)
