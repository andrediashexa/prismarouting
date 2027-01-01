# As MIBs padrão que a caixa serve

Esta página mostra o que o agente SNMP serve nas **MIBs padrão**, aquelas que qualquer NMS já conhece sem template: processador, memória, portas, roteamento, NAT, VRRP, LACP e sensores. Faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).


:::info
**Em poucas palavras:** uma **MIB** é o "dicionário" que diz qual número (OID) corresponde a qual informação. A caixa serve as MIBs padrão das portas do dataplane, do roteamento, do NAT, do VRRP, do LACP e dos módulos ópticos. Nada precisa ser configurado além de `snmp enabled yes`.

:::

# O que é servido

| Assunto | MIBs | Desde | Página |
|---------|------|-------|--------|
| a caixa, processador, memória e discos | SNMPv2-MIB, HOST-RESOURCES-MIB, UCD-SNMP-MIB | 0\.141.3 | [A caixa, as portas e os endereços](/s/wiki/doc/a-caixa-as-portas-e-os-enderecos-jFgJC5Nzm5) |
| as portas do dataplane | IF-MIB | 0\.141.5 | [A caixa, as portas e os endereços](/s/wiki/doc/a-caixa-as-portas-e-os-enderecos-jFgJC5Nzm5) |
| os endereços das interfaces | IP-MIB | 0\.145.1 | [A caixa, as portas e os endereços](/s/wiki/doc/a-caixa-as-portas-e-os-enderecos-jFgJC5Nzm5) |
| BGP, OSPF, OSPFv3, IS-IS e tamanho da tabela de rotas | BGP4-MIB, OSPF-MIB, OSPFV3-MIB, ISIS-MIB, BGP4V2-MIB | 0\.142.0 | [Roteamento: BGP, OSPF e IS-IS](/s/wiki/doc/roteamento-bgp-ospf-e-is-is-sLgO0xQ479) |
| timeouts e pools do CGNAT | RFC 4008, NATV2-MIB | NATV2: 0.144.2 | [NAT, VRRP e LACP](/s/wiki/doc/nat-vrrp-e-lacp-uy6M9J00B8) |
| VRRP e LACP | VRRPV3-MIB, IEEE8023-LAG-MIB | 0\.144.3 e 0.144.4 | [NAT, VRRP e LACP](/s/wiki/doc/nat-vrrp-e-lacp-uy6M9J00B8) |
| chassi, portas com gaiola, módulos e sensores | ENTITY-MIB, ENTITY-SENSOR-MIB | —     | [Inventário e sensores](/s/wiki/doc/inventario-e-sensores-SezLgGhJsx) |

O que não tem OID padrão (pools em detalhe, descartes, registros de conexão, estado da caixa) está em [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER).

# O que vale alertar, nas MIBs padrão

| Condição | Objeto | Por quê |
|----------|--------|---------|
| disco do log de retenção enchendo | `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) igual a 1 | disco cheio em `/var/log/prisma-routing` é o log de um ano de registros de conexão parando de gravar |
| vizinho BGP IPv4 fora | `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<endereço do vizinho>`) diferente de 6 (*established*) | sessão caída |
| vizinho BGP IPv6 fora | `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<endereço>`, tipo 1 = IPv4, 2 = IPv6) diferente de 6 | a BGP4-MIB só conhece vizinhos IPv4 |
| vizinho OSPF fora | `ospfNbrState` diferente de 8 (*full*) | adjacência incompleta |
| vizinho OSPFv3 fora | `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) diferente de 8 | idem, OSPFv3 |
| adjacência IS-IS fora | `isisISAdjState` diferente de 3 (*up*) | adjacência caída |
| rotas sumindo | queda brusca em `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) | uma sessão que caiu levando as rotas junto |
| troca de master no VRRP | `vrrpv3OperationsStatus` | troca de papel no HA |
| membro saindo do bundle | `dot3adAggPortAttachedAggID` vai a 0, ou `dot3adAggPortDebugMuxState` deixa de ser `collectingDistributing` | o bundle perdeu uma perna |


:::info
Um núcleo de **worker** (o núcleo dedicado a encaminhar pacotes) aparece com carga de 100% sempre: ele não dorme, fica consultando a placa. Não alerte nisso. A carga real do dataplane não é essa, e entra numa próxima etapa do SNMP.

:::

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
