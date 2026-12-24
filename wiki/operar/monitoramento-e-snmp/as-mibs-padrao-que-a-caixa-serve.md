# As MIBs padrão que a caixa serve

O que o agente serve nas MIBs padrão: processador, memória, portas, roteamento, VRRP, LACP e sensores. Esta página faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

## A caixa, o processador, a memória e os discos

A partir da versão 0.141.3, a NMS lê também o que o net-snmp da própria caixa já sabe responder — antes isso ficava fora da visão, e uma consulta à caixa não trazia nem o nome dela:

| Grupo | OID | O que traz |
|-------|-----|------------|
| sistema (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` com o produto e a versão instalada, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | processadores, memória e armazenamento, processos rodando |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | carga, memória, e a tabela de discos (`dskTable`) |

A tabela de discos já vem com dois limites: a raiz, que avisa com menos de 10% livre, e **o sistema de arquivos do log de retenção** (`/var/log/prisma-routing`), que avisa com menos de 15% livre. Esse é o que importa: disco cheio ali é o log que guarda um ano de registros de conexão parando de gravar. Na NMS, alerte em `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) igual a 1.

Um núcleo de worker aparece com carga de 100% sempre: ele não dorme, fica consultando a placa. A carga real do dataplane não é essa — ela entra numa próxima etapa do SNMP.

## As portas do dataplane, pela IF-MIB

A partir da versão 0.141.5, a `ifTable` e a `ifXTable` da caixa são as portas **do dataplane** — as que carregam os assinantes —, e não as que o Linux enxerga. Antes, a NMS que percorria a IF-MIB via só `lo` e a placa de gerência.

| Objeto | O que traz |
|--------|------------|
| `ifName`, `ifDescr` | o nome da porta, o mesmo da VTY |
| `ifAlias` | a `description` configurada na VTY |
| `ifHighSpeed`, `ifSpeed` | a velocidade do enlace, como `show hardware-interfaces` informa |
| `ifAdminStatus`, `ifOperStatus` | ligada na configuração, e com enlace |
| `ifHCInOctets`, `ifHCOutOctets` e os de pacotes | os contadores de 64 bits, somando todas as threads do dataplane |

Entram todas as portas do dataplane, incluindo as sub-interfaces, e as placas físicas que continuam com o Linux, como a de gerência. Ficam de fora as internas: `local0` e as `tap` que ligam o dataplane ao roteamento.

O `ifIndex` de cada porta é guardado pelo nome, então uma porta **mantém a mesma linha** quando o dataplane reinicia — a NMS não mistura o histórico de uma porta com o de outra.

## O roteamento: BGP, OSPF e IS-IS

A partir da versão 0.142.0, as sessões de roteamento aparecem nas MIBs padrão, servidas pelos próprios daemons que as rodam — o que a NMS lê é o estado do daemon, não uma cópia dele:

| MIB | OID | O que traz |
|-----|-----|------------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | cada vizinho: estado da sessão, AS remoto, updates, último erro |
| OSPF-MIB | `.1.3.6.1.2.1.14` | vizinhos e seus estados, interfaces, tamanho da LSDB |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | o mesmo, para o OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adjacências e circuitos |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | cada vizinho BGP, **IPv4 e IPv6** (inclusive os *unnumbered*, por link-local): estado, AS remoto, erros e contadores de prefixos por família — a partir da 0.144.5 |

O que vale alertar: `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<endereço do vizinho>`) diferente de 6 (*established*), `ospfNbrState` diferente de 8 (*full*) e `isisISAdjState` diferente de 3 (*up*). O mesmo vale para o OSPFv3: `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) diferente de 8. Os quatro foram conferidos pelos testes do produto numa sessão real (o do OSPFv3 a partir da versão 0.142.1). A BGP4-MIB só conhece vizinhos IPv4; para um vizinho IPv6 use `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<endereço>`, tipo 1 = IPv4, 2 = IPv6), que também deve ser 6.

A partir da versão 0.142.1, o tamanho da tabela de rotas também responde: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) conta as rotas IPv4 e IPv6. (`ipCidrRouteNumber`, a versão antiga só IPv4, não é respondido pelo net-snmp da caixa.) A tabela em si fica de fora de propósito: com a tabela completa da internet são perto de um milhão de linhas, e uma NMS que a percorresse pesaria na caixa a cada consulta. Uma queda brusca nesse número é uma sessão que caiu levando as rotas junto.

Nada precisa ser configurado além do `snmp enabled yes`: o commit liga o vínculo dos daemons de roteamento com o agente.


:::info
**Ao desligar o SNMP**, os daemons de roteamento continuam procurando o agente até a próxima vez que o FRR reiniciar — o FRR não permite desfazer esse vínculo com ele rodando — e o `commit` avisa isso. Nesse intervalo o log do FRR registra uma tentativa de conexão a cada 15 segundos por daemon. Na próxima inicialização do FRR (um reboot, por exemplo) o vínculo sai.

:::

## Timeouts, pela RFC 4008

`natDefTimeouts` em `.1.3.6.1.2.1.123.1.1` — seis objetos que mapeiam exatamente nos timeouts deste equipamento, então uma NMS existente os lê sem template customizado.

| OID sob `.1.3.6.1.2.1.123.1.1` | Objeto da RFC 4008 | Timeout desta caixa |
|------------------------------|--------------------|---------------------|
| `.1.0`                       | `natBindDefIdleTimeout` | `port-holddown`     |
| `.2.0`                       | `natUdpDefIdleTimeout` | `udp`               |
| `.3.0`                       | `natIcmpDefIdleTimeout` | `icmp`              |
| `.4.0`                       | `natOtherDefIdleTimeout` | `gre`               |
| `.5.0`                       | `natTcpDefIdleTimeout` | `tcp-established`   |
| `.6.0`                       | `natTcpDefNegTimeout` | `tcp-transitory`    |

O resto da RFC 4008 é por interface ou por *binding*: este equipamento não rastreia nenhuma dessas formas, e por *binding* significaria percorrer a tabela de sessões, coisa que nenhum `show` daqui tem permissão de fazer.

## O CGNAT na MIB padrão do IETF: NATV2-MIB

A partir da versão 0.144.2 a caixa serve também a **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), a MIB que o IETF definiu para NAT e CGNAT — uma NMS que já a conhece lê os pools sem template nosso. Cada pool aparece como uma instância de NAT, com o nome dele, o tipo de filtragem, a faixa de portas, os assinantes e portas em uso agora, as portas recusadas e as faixas de endereços públicos.

Só os números agregados: não há tabela com uma linha por assinante nem por sessão, que numa caixa em produção seriam milhões de linhas. Para os detalhes que a RFC não cobre — capacidade garantida, ocupação, carga por worker — vale a MIB do Prisma, abaixo.

## O VRRP na MIB padrão do IETF: VRRPV3-MIB

A partir da versão 0.144.3 a caixa serve também a **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) para os roteadores virtuais VRRP do dataplane. Cada roteador é uma linha indexada pelo ifIndex da interface (o mesmo da IF-MIB), pelo VRID e pela família de endereço (1 = IPv4, 2 = IPv6), com o estado (inicializando, backup, master), a prioridade, o MAC virtual, o intervalo de anúncio, os modos preempt e accept e os endereços virtuais.

Para alertar numa troca de master, acompanhe `vrrpv3OperationsStatus`: o dataplane não guarda contadores por roteador, então a tabela de estatísticas e as notificações da RFC não são servidas.

## O LACP na MIB padrão do IEEE: IEEE8023-LAG-MIB

A partir da versão 0.144.4 a caixa serve também a **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) para os bundles LACP do dataplane. Cada bundle e cada membro aparecem pelo ifIndex da interface (o mesmo da IF-MIB): o sistema e a prioridade do parceiro, as chaves, a que bundle cada membro está ligado, o estado LACP dos dois lados, os LACPDUs recebidos, enviados e inválidos, e o estado das máquinas de recepção e de mux.

Para alertar quando um membro sai do bundle, acompanhe `dot3adAggPortAttachedAggID` (vai a 0) ou `dot3adAggPortDebugMuxState` (deixa de ser `collectingDistributing`). Os valores administrativos do parceiro, as tabelas de conversação e o DRNI não são servidos: o dataplane não os tem.

## Os endereços das interfaces: IP-MIB

A partir da versão 0.145.1 as tabelas de endereços da **IP-MIB** (`ipAddrTable`, `ipAddressTable` e `ipAddressPrefixTable`) listam os endereços das interfaces do dataplane, IPv4 e IPv6, **com o mesmo ifIndex da IF-MIB**. É por essa ligação que a NMS (o Zabbix, por exemplo) descobre qual endereço está em qual interface. Antes, ela via os endereços das interfaces espelho do Linux, com uma numeração que não batia com nenhuma porta da IF-MIB.

`ipForwarding` e `ipv6IpForwarding` respondem 1 (*forwarding*): a caixa é um roteador. Endereços link-local IPv6 ficam de fora.

## O inventário e os sensores: ENTITY-MIB e ENTITY-SENSOR-MIB

A caixa serve também a **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) e a **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), que toda NMS lê sem template: o chassi, cada porta que tem gaiola, o módulo dentro dela e o diagnóstico (DDM) do módulo como sensores. São as mesmas leituras de `prTransceiver` e de `show interface transceiver`, decodificadas pelo mesmo código.

O índice (`entPhysicalIndex`) sai do **ifIndex da porta na IF-MIB**, que não muda com reboot nem com placa nova — então o histórico de um sensor na NMS também não se perde:

| O quê | `entPhysicalIndex` |
|-------|------------------|
| o chassi | 1                |
| a porta | ifIndex × 1000   |
| o módulo na porta | ifIndex × 1000 + 1 |
| temperatura e tensão do módulo | \+ 2 e + 3       |
| bias, TX e RX da faixa *n* | \+ 10*n* + 1, + 2 e + 3 |

Numa porta de ifIndex 1, por exemplo: porta 1000, módulo 1001, temperatura 1002, tensão 1003, bias 1011, TX 1012 e RX 1013. O módulo traz fabricante, modelo (*part number*), número de série, revisão e data de fabricação (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`), e `entAliasMappingIdentifier` liga cada porta ao seu ifIndex.

Os sensores usam as unidades da RFC: temperatura em centésimos de grau, tensão em décimos de milivolt, bias em microampères, e **potência óptica em watts** — décimos de microwatt, a resolução do próprio módulo. A RFC 3433 não tem dBm (o `dBm` que algumas NMS conhecem é de uma MIB da Cisco); em dBm, a potência continua em `prXcvrLaneRxPower` e `prXcvrLaneTxPower`. Os **limites do próprio módulo** ficam na MIB do Prisma, em `prSensorThresholdTable` (`.1.21`), com o mesmo índice e a mesma unidade do sensor, e `prSensorLevel` diz onde a leitura está em relação a eles. A RFC 3433 não tem limites: ela manda a NMS gravar os seus, e esta caixa é somente leitura — e os limites são os gravados no módulo.

**Uma placa que não lê módulo não aparece** — virtio, uma TAP: não há gaiola para mostrar. Uma gaiola vazia aparece como porta sem módulo, e um módulo sem DDM ou de cobre aparece sem sensores. Quando um módulo entra, sai ou é trocado (outro número de série na mesma gaiola), `entLastChangeTime` muda e a caixa envia o aviso `entConfigChange` da própria ENTITY-MIB.

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
