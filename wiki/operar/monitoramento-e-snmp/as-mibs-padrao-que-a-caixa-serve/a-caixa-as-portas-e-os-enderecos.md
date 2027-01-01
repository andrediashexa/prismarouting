# A caixa, as portas e os endereços

Esta página mostra o que as MIBs padrão trazem sobre a própria caixa (nome, processador, memória, discos), as portas do dataplane e os endereços das interfaces.


:::info
**Em poucas palavras:** a IF-MIB mostra as portas **do dataplane**, as que carregam os assinantes, e cada porta mantém o mesmo `ifIndex` depois de um reinício. Alerte no disco do log de retenção com `dskErrorFlag`.

:::

# A caixa, o processador, a memória e os discos

A partir da versão 0.141.3, a NMS lê também o que o net-snmp da própria caixa já sabe responder. Antes, isso ficava fora da visão, e uma consulta à caixa não trazia nem o nome dela.

| Grupo | OID | O que traz |
|-------|-----|------------|
| sistema (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` com o produto e a versão instalada, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | processadores, memória e armazenamento, processos rodando |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | carga, memória, e a tabela de discos (`dskTable`) |

A tabela de discos já vem com dois limites:

* a raiz, que avisa com menos de 10% livre;
* **o sistema de arquivos do log de retenção** (`/var/log/prisma-routing`), que avisa com menos de 15% livre.

Esse segundo é o que importa: disco cheio ali é o log que guarda um ano de registros de conexão parando de gravar. Na NMS, alerte em `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) igual a 1.

Um núcleo de worker aparece com carga de 100% sempre: ele não dorme, fica consultando a placa. A carga real do dataplane não é essa; ela entra numa próxima etapa do SNMP.

# As portas do dataplane, pela IF-MIB

A partir da versão 0.141.5, a `ifTable` e a `ifXTable` da caixa são as portas **do dataplane** (as que carregam os assinantes), e não as que o Linux enxerga. Antes, a NMS que percorria a IF-MIB via só `lo` e a placa de gerência.

| Objeto | O que traz |
|--------|------------|
| `ifName`, `ifDescr` | o nome da porta, o mesmo da VTY |
| `ifAlias` | a `description` configurada na VTY |
| `ifHighSpeed`, `ifSpeed` | a velocidade do enlace, como `show hardware-interfaces` informa |
| `ifAdminStatus`, `ifOperStatus` | ligada na configuração, e com enlace |
| `ifHCInOctets`, `ifHCOutOctets` e os de pacotes | os contadores de 64 bits, somando todas as threads do dataplane |

* **Entram:** todas as portas do dataplane, incluindo as sub-interfaces, e as placas físicas que continuam com o Linux, como a de gerência.
* **Ficam de fora:** as internas, `local0` e as `tap` que ligam o dataplane ao roteamento.

O `ifIndex` de cada porta é guardado pelo nome, então uma porta **mantém a mesma linha** quando o dataplane reinicia. A NMS não mistura o histórico de uma porta com o de outra.

# Os endereços das interfaces: IP-MIB

A partir da versão 0.145.1, as tabelas de endereços da **IP-MIB** (`ipAddrTable`, `ipAddressTable` e `ipAddressPrefixTable`) listam os endereços das interfaces do dataplane, IPv4 e IPv6, **com o mesmo ifIndex da IF-MIB**. É por essa ligação que a NMS (o Zabbix, por exemplo) descobre qual endereço está em qual interface. Antes, ela via os endereços das interfaces espelho do Linux, com uma numeração que não batia com nenhuma porta da IF-MIB.

* `ipForwarding` e `ipv6IpForwarding` respondem 1 (*forwarding*): a caixa é um roteador.
* Endereços link-local IPv6 ficam de fora.

# Próximo passo

[Roteamento: BGP, OSPF e IS-IS](/s/wiki/doc/roteamento-bgp-ospf-e-is-is-sLgO0xQ479)
