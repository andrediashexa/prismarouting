# Desvio de tráfego: quando o túnel falha e como acompanhar

Esta página mostra o que acontece com uma regra de desvio quando o túnel dela não pode levar o tráfego, quanto tempo isso leva e como ver o estado de cada regra.


:::info
**Em poucas palavras:** a regra "volta para a tabela de roteamento" (`FALLEN BACK`) quando o túnel cai, é rebaixado pela qualidade ou perde a sessão BFD, e volta a desviar (`steering`) quando ele se recupera. `show traffic-steering` mostra o estado e o motivo.

:::

# Quando o túnel não pode levar o tráfego

| O túnel | O que acontece | Quanto demora (medido) |
|---------|----------------|------------------------|
| caiu (`shutdown`, ou o dataplane o vê cair) | o tráfego segue a tabela de roteamento | na hora                |
| rebaixado pela qualidade medida | os caminhos desviados por ele saem, e voltam quando ele volta a ser bom | o tempo de espera da qualidade e mais um segundo: 7,5 a 7,7 s com +100 ms no link e `quality hold 3` |
| a sessão BFD dele caiu | os caminhos desviados saem, e voltam quando ela sobe | 0,5 a 1,3 s depois que a outra ponta parou de responder |

* Um túnel com uma sessão BFD configurada que nunca subiu não recebe tráfego desviado.
* Um `commit` no meio de um rebaixamento não põe o tráfego de volta no caminho ruim.

# Ver o estado das regras

```
prisma> show traffic-steering
  interfaces  pg0
  families    IPv4, IPv6
  rule R1     203.0.113.0/24, any DSCP, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              4000 packets matched
  rule R2     any destination, DSCP ef, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              9000 packets matched
  rule R3     198.51.100.128/25, DSCP ef, via tun0
              steering for 46 s; 2000 packets matched
  classifier  IPv4 dscp 46 9000 packets, IPv4 any 5000 packets, IPv6 dscp 46
              5000 packets, IPv6 any 1000 packets
```

Cada regra diz se está desviando (`steering`) ou se voltou para a tabela de roteamento (`FALLEN BACK`) e por quê: o túnel caiu, foi rebaixado (com o número que o rebaixou) ou a sessão BFD dele caiu. Os pacotes são os que as rotas da regra contaram.

| Onde mais olhar | O que mostra |
|-----------------|--------------|
| `show log kind steering` | cada regra que voltou para a tabela de roteamento, com o motivo, e cada uma que voltou a desviar |
| SNMP            | a tabela `prSteeringRuleTable` da PRISMA-ROUTING-MIB; o template do Zabbix abre um aviso para uma regra que voltou para a tabela de roteamento |
| API             | `ListSteeringRules` traz cada regra e o estado dela; as sentenças vêm na área `steering` do `GetConfig` |

# Como saber se deu certo

* `show traffic-steering`: toda regra `steering`, e os pacotes de cada uma subindo enquanto o tráfego passa.
* `show running-config` mostra o bloco `traffic-steering` como foi digitado.
* Teste com um `shutdown` no túnel de uma regra: a regra aparece `FALLEN BACK` com `tun<n> is down`, e volta a `steering` no `no shutdown`.

# Ver também

* [SD-WAN: desvio de tráfego por prefixo e DSCP](/s/wiki/doc/sd-wan-desvio-de-trafego-por-prefixo-e-dscp-HOMi2r7wC8): as regras
* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi): o rebaixamento
