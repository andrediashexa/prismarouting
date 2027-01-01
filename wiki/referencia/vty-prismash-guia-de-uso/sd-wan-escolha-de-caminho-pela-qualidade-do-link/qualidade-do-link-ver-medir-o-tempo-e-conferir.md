# Qualidade do link: ver, medir o tempo e conferir

Esta página mostra as telas da qualidade medida, onde mais acompanhar (log, SNMP, API) e quanto tempo a troca de caminho leva, medido em laboratório.


:::info
**Em poucas palavras:** `show quality` dá o resumo de todos os túneis; `show tunnel tun<n>` diz por que um túnel foi rebaixado e o que isso fez. A troca leva cerca de 10 segundos com `quality hold 5`.

:::

# As telas

O resumo, um túnel por linha:

```
prisma> show quality
  tunnel  by       loss   latency   jitter  state
  tun0    stamp      0%   13.3 ms   4.1 ms  good
  tun1    stamp      0%   13.2 ms   4.1 ms  good
```

Um túnel rebaixado, por que, e o que isso fez:

```
prisma> show tunnel tun0
  ...
    quality       probe stamp to 10.255.1.1
                  STAMP (RFC 8762), round trip and each direction
    thresholds    loss 5%, latency 60 ms, jitter 30 ms; hold 5 s, hysteresis 20%
    measured      loss 0%, latency 92.5 ms, jitter 3.5 ms (50 probes)
    each way      out: loss 0%, jitter 4.0 ms; back: loss 0%, jitter 3.4 ms
    path          DEMOTED 1 s ago: latency 92.6 ms over 60 ms
    routes        learned over it: local-preference 99
                  announced over it: prepended 1x, community 65535:0
```

Medido por ICMP, a tela diz que não há número de um sentido:

```
prisma> show tunnel tun2
  ...
    quality       probe icmp to 10.255.3.2
                  ICMP echo, round trip only: no one-way figure
```

| Onde mais olhar | O que mostra |
|-----------------|--------------|
| `show bgp ipv4 unicast <prefixo>` | a rota pelo caminho rebaixado com `localpref 99` |
| `show log kind quality` | cada rebaixamento, cada volta e cada troca de ordem, com o motivo; e "every measured path is bad; traffic stays on the best of them" quando todos estão ruins |
| SNMP            | a tabela `prPathQualityTable` da PRISMA-ROUTING-MIB; o template do Zabbix abre um problema para um caminho rebaixado |
| API             | `ListTunnels` traz os números, o estado e o motivo; `TunnelConfig` as sentenças |

# Quanto demora e quanto custa

Medido em laboratório, com uma filial e um hub ligados por dois túneis sobre duas WANs, limites de perda 5 %, latência 60 ms e jitter 30 ms, `quality hold 5`:

| Mudança | O tráfego mudou de caminho depois de |
|---------|--------------------------------------|
| \+80 ms numa WAN | 10,7 s: 4,8 s até a média dos últimos 5 s passar de 60 ms, os 5 s de espera, e 0,9 s até o roteamento e o dataplane |
| a WAN de volta ao normal | 9,6 s                                |
| 10 % de perda numa WAN | de 8,7 a 19,1 s: 10 % de 50 sondas oscila, a média de 5 s às vezes cai abaixo de 5 % e a espera recomeça |
| as duas ruins, e a melhor passa a ser a pior | 10,2 s                               |

* **No limite**: com a latência posta de modo que a média passou de 60 ms em metade das leituras durante 90 s, o tráfego mudou de caminho **uma vez** e não voltou: a volta só acontece abaixo de 48 ms. Sem tempo de espera e sem histerese, oscila.
* **Precisão**: a sonda passa pelo Linux nas duas pontas, e mesmo assim ficou a menos de 2,1 ms da ida e volta medida pelo próprio dataplane, contra limites de dezenas de milissegundos.
* **Custo**: 1 % de um núcleo para três caminhos.
* **Depois de um reboot**, todo caminho começa bom e é medido de novo.

# Como saber se deu certo

* `show quality` em cada ponta: todos os caminhos `good`, com números parecidos dos dois lados.
* `show tunnel tun0` mostra `STAMP` para um túnel até outra caixa Prisma e `ICMP echo` para um de outro fabricante.
* `show log kind quality` vazio num link estável. Um caminho que entra e sai de rebaixamento pede um `quality hold` maior ou limites mais folgados.

# Ver também

* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi): a visão geral
* [Desvio de tráfego: quando o túnel falha e como acompanhar](/s/wiki/doc/desvio-de-trafego-quando-o-tunel-falha-e-como-acompanhar-s7zDmRfnkH): o rebaixamento também tira uma regra de desvio do túnel
