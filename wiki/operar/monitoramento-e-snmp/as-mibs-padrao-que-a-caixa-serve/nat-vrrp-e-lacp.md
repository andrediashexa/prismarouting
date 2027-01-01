# NAT, VRRP e LACP

Esta página mostra como os timeouts e os pools do CGNAT, os roteadores VRRP e os bundles LACP aparecem nas MIBs padrão do IETF e do IEEE.


:::info
**Em poucas palavras:** os timeouts saem pela RFC 4008, os pools pela NATV2-MIB (só números agregados), o VRRP pela VRRPV3-MIB e o LACP pela IEEE8023-LAG-MIB. Uma NMS que já conhece essas MIBs lê tudo sem template.

:::

# Timeouts, pela RFC 4008

`natDefTimeouts`, em `.1.3.6.1.2.1.123.1.1`, são seis objetos que mapeiam exatamente nos timeouts deste equipamento. Uma NMS existente os lê sem template customizado.

| OID sob `.1.3.6.1.2.1.123.1.1` | Objeto da RFC 4008 | Timeout desta caixa |
|------------------------------|--------------------|---------------------|
| `.1.0`                       | `natBindDefIdleTimeout` | `port-holddown`     |
| `.2.0`                       | `natUdpDefIdleTimeout` | `udp`               |
| `.3.0`                       | `natIcmpDefIdleTimeout` | `icmp`              |
| `.4.0`                       | `natOtherDefIdleTimeout` | `gre`               |
| `.5.0`                       | `natTcpDefIdleTimeout` | `tcp-established`   |
| `.6.0`                       | `natTcpDefNegTimeout` | `tcp-transitory`    |

O resto da RFC 4008 é por interface ou por *binding* (cada mapeamento individual). Este equipamento não rastreia nenhuma dessas formas, e por *binding* significaria percorrer a tabela de sessões, coisa que nenhum `show` daqui tem permissão de fazer.

# O CGNAT na NATV2-MIB

A partir da versão 0.144.2, a caixa serve também a **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), a MIB que o IETF definiu para NAT e CGNAT. Uma NMS que já a conhece lê os pools sem template nosso.

Cada pool aparece como uma instância de NAT, com:

* o nome e o tipo de filtragem;
* a faixa de portas;
* os assinantes e as portas em uso agora;
* as portas recusadas;
* as faixas de endereços públicos.

São só os números agregados: não há tabela com uma linha por assinante nem por sessão, que numa caixa em produção seriam milhões de linhas. Para o que a RFC não cobre (capacidade garantida, ocupação, carga por worker), vale a [MIB do Prisma](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER).

# O VRRP na VRRPV3-MIB

O **VRRP** é o protocolo que faz duas caixas dividirem um endereço de serviço, com uma ativa e outra de reserva. A partir da versão 0.144.3, a caixa serve a **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) para os roteadores virtuais VRRP do dataplane.

Cada roteador é uma linha indexada pelo ifIndex da interface (o mesmo da IF-MIB), pelo VRID e pela família de endereço (1 = IPv4, 2 = IPv6). A linha traz o estado (inicializando, backup, master), a prioridade, o MAC virtual, o intervalo de anúncio, os modos preempt e accept e os endereços virtuais.

Para alertar numa troca de master, acompanhe `vrrpv3OperationsStatus`. O dataplane não guarda contadores por roteador, então a tabela de estatísticas e as notificações da RFC não são servidas.

# O LACP na IEEE8023-LAG-MIB

O **LACP** junta várias portas físicas num **bundle**, uma porta lógica só. A partir da versão 0.144.4, a caixa serve a **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) para os bundles LACP do dataplane.

Cada bundle e cada membro aparecem pelo ifIndex da interface (o mesmo da IF-MIB): o sistema e a prioridade do parceiro, as chaves, a que bundle cada membro está ligado, o estado LACP dos dois lados, os LACPDUs recebidos, enviados e inválidos, e o estado das máquinas de recepção e de mux.

Para alertar quando um membro sai do bundle, acompanhe `dot3adAggPortAttachedAggID` (vai a 0) ou `dot3adAggPortDebugMuxState` (deixa de ser `collectingDistributing`).

Os valores administrativos do parceiro, as tabelas de conversação e o DRNI não são servidos: o dataplane não os tem.

# Próximo passo

[Inventário e sensores](/s/wiki/doc/inventario-e-sensores-SezLgGhJsx)
