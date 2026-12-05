# SD-WAN: desvio de tráfego por prefixo e DSCP

Como mandar por um túnel escolhido o tráfego de uma LAN que vai para um prefixo, que leva uma marca DSCP, ou as duas coisas - a voz por um link, um site por outro - e deixar o resto onde a tabela de roteamento manda. Para quem já tem túneis entre os sites.


:::info
O desvio passa por cima da tabela de roteamento só para o tráfego que uma regra pega. Quando o túnel da regra não pode levá-lo - caiu, foi rebaixado pela qualidade medida (página *SD-WAN: escolha de caminho pela qualidade do link*) ou a sessão BFD dele caiu - o tráfego volta para onde a tabela de roteamento manda, sozinho.

:::

## 1. As regras

```
configure
 traffic-steering
  interface ens20
  rule FILIAL-B
   match destination 203.0.113.0/24
   via tun1
   exit
  rule VOZ
   match dscp ef
   via tun1
   exit
  rule VOZ-MATRIZ
   match destination 198.51.100.128/25
   match dscp ef
   via tun0
   exit
  exit
 commit
```

| Sentença | Onde | O que faz |
|----------|------|-----------|
| `traffic-steering` | modo de configuração | o nível; `no traffic-steering` tira o bloco inteiro |
| `interface <interface>` | dentro dele | uma LAN em que as regras valem, para o tráfego que chega por ela; pode repetir |
| `rule <nome>` | dentro dele | uma regra, criada ao entrar nela: 1 a 32 letras, dígitos, `.`, `_` ou `-` |
| `match destination <prefixo>` | dentro da regra | o prefixo de destino que ela pega, IPv4 ou IPv6; sem ela, qualquer destino |
| `match dscp <valor>` | dentro da regra | a marca DSCP que ela pega: 0 a 63, `ef`, `af11` a `af43`, `cs0` a `cs7` ou `default`; os dois bits de ECN não são lidos; sem ela, qualquer DSCP |
| `via tun<n>` | dentro da regra | o túnel por onde o tráfego dela sai |

Cada sentença sai com `no` na frente: `no interface <interface>`, `no rule <nome>`, e dentro da regra `no match destination`, `no match dscp`, `no via`.

* **O prefixo mais específico decide entre as regras**, como em todo roteador: no exemplo, um pacote EF para 198.51.100.200 sai pelo tun0 (o /25 de VOZ-MATRIZ), qualquer outro EF pelo tun1 (VOZ), e qualquer coisa para 203.0.113.0/24 pelo tun1, com qualquer DSCP (FILIAL-B).
* **O tráfego da própria caixa fica onde está.** Um pacote para um endereço da caixa, ou para uma sub-rede em que ela está ligada, nunca é desviado, mesmo com uma regra para qualquer destino.
* **IPv4 e IPv6.** Uma regra com destino desvia a família do destino; uma só com DSCP desvia cada família em que o túnel tem endereço.

O `commit check` recusa, antes de mexer no dataplane: uma regra que não pega nada (sem destino e sem DSCP) ou sem túnel; um túnel que a configuração não tem, ou sem endereço da família da regra; duas regras com o mesmo match (`dscp ef` e `dscp 46` são o mesmo); uma regra para um destino dentro de uma sub-rede ligada à caixa; uma interface que é túnel, loopback ou subinterface de VLAN, ou que tem CGNAT; interfaces em VRFs diferentes, ou o túnel de uma regra numa VRF diferente da delas; e uma VRF numerada de 2147483000 a 2147483646, que são as tabelas que o desvio usa.

## 2. Quando o túnel não pode levar o tráfego

| O túnel | O que acontece | Quanto demora (medido) |
|---------|----------------|------------------------|
| caiu (`shutdown`, ou o dataplane o vê cair) | o tráfego segue a tabela de roteamento | na hora                |
| rebaixado pela qualidade medida | os caminhos desviados por ele saem, e voltam quando ele volta a ser bom | o tempo de espera da qualidade e mais um segundo: 7,5 a 7,7 s com +100 ms no link e `quality hold 3` |
| a sessão BFD dele caiu | os caminhos desviados saem, e voltam quando ela sobe | 0,5 a 1,3 s depois que a outra ponta parou de responder |

Um túnel com uma sessão BFD configurada que nunca subiu não recebe tráfego desviado. Um `commit` no meio de um rebaixamento não põe o tráfego de volta no caminho ruim.

## 3. Ver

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

* `show log kind steering`: cada regra que voltou para a tabela de roteamento, com o motivo, e cada uma que voltou a desviar.
* SNMP: a tabela `prSteeringRuleTable` da PRISMA-ROUTING-MIB, e o template do Zabbix abre um aviso para uma regra que voltou para a tabela de roteamento.
* API: `ListSteeringRules` traz cada regra e o estado dela; as sentenças vêm na área `steering` do `GetConfig`.

# Como conferir

* `show traffic-steering`: toda regra `steering`, e os pacotes de cada uma subindo enquanto o tráfego passa;
* `show running-config` mostra o bloco `traffic-steering` como foi digitado;
* um `shutdown` no túnel de uma regra: a regra aparece `FALLEN BACK` com `tun<n> is down`, e volta a `steering` no `no shutdown`.

# Ver também

* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) — o rebaixamento que tira uma regra do túnel
* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — os túneis entre os sites
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — os túneis
