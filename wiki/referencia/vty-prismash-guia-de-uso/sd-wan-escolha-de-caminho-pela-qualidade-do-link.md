# SD-WAN: escolha de caminho pela qualidade do link

Como fazer a caixa medir perda, latência e jitter de cada túnel e tirar o tráfego de um caminho ruim antes que ele caia, de volta quando ele se recupera, sem oscilar no limite. Para quem já tem uma filial ligada ao hub por dois ou mais túneis com eBGP.


:::info
Esta página parte do desenho da página *SD-WAN: hub e filiais com BGP*: túneis, eBGP com um AS por site e a política `OVERLAY-IN`/`OVERLAY-OUT`. O BFD continua dizendo quando um caminho está **morto**; a qualidade só ordena os caminhos que estão **vivos**.

:::

## O desenho

```mermaid
flowchart LR
    P["sondas em todo caminho"] --> M["perda, latência, jitter"]
    M --> J{"dentro dos<br/>limites?"}
    J -- "não, pelo tempo de espera" --> D["rotas do caminho<br/>perdem preferência"]
    J -- "sim, abaixo do limite menos a histerese,<br/>pelo tempo de espera" --> R["preferência de volta"]
    D --> C["prepend e comunidade<br/>pedem o mesmo à outra ponta"]
```

* **Um caminho é um túnel.** Uma filial com duas WANs tem um túnel por WAN até o hub; cada um é medido sozinho.
* **Medido o tempo todo**: uma sonda a cada 100 ms, e os números são dos últimos 5 segundos (50 sondas: uma perdida é 2 %).
* **Nada é retirado.** Um caminho ruim continua levando tráfego quando não há outro melhor, e com todos ruins o tráfego fica no menos ruim.

## 1. Medir um túnel

Na filial, em cada túnel até o hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

| Sentença | O que faz | Padrão |
|----------|-----------|--------|
| `quality probe stamp` | mede com STAMP (RFC 8762): ida e volta, e a perda e o jitter de **cada sentido**. Para uma caixa Prisma na outra ponta | não medido |
| `quality probe icmp` | mede com ping (ICMP echo): **só ida e volta**, sem número de um sentido. Para um roteador de outro fabricante | não medido |
| `... destination <endereço>` | para onde vão as sondas; sem ela, a outra ponta do /30 ou /31 do túnel | a outra ponta |
| `quality threshold loss <1-100>` | perda acima da qual o caminho é ruim, em % | nenhum |
| `quality threshold latency <1-60000>` | a média da ida e volta, em ms | nenhum |
| `quality threshold jitter <1-60000>` | a diferença média entre duas idas e voltas seguidas, em ms | nenhum |
| `quality hold <0-3600>` | segundos que o caminho precisa ficar ruim - ou bom de novo - antes de mudar | 10     |
| `quality hysteresis <0-90>` | quanto abaixo de cada limite, em %, o caminho precisa ficar para voltar | 20     |

Os três limites podem ir numa linha só ou em linhas separadas, e qualquer um pode faltar. Sem nenhum limite o túnel é **medido e nunca rebaixado**: serve para olhar antes de decidir os números.

**Toda caixa responde STAMP em todo túnel**, sozinha: o hub não precisa de configuração para que a filial o meça, e vice-versa. Um equipamento de outro fabricante que fale STAMP ou TWAMP Light também é respondido, num túnel. Na WAN, nunca.

O `commit check` recusa sentenças `quality` sem `quality probe`, e um túnel sem endereço para onde sondar (um /24 sem `destination`). Avisa quando uma sessão BGP pelo túnel não tem política de importação: é por ela que o rebaixamento chega às rotas.

## 2. O que um caminho rebaixado faz no roteamento

Os caminhos rebaixados ficam em ordem, do menos ruim para o pior:

|     | Rotas aprendidas pelo caminho | Rotas anunciadas pelo caminho |
|-----|-------------------------------|-------------------------------|
| o menos ruim | `local-preference 99`         | o AS da caixa repetido uma vez, comunidade `65535:0` |
| o seguinte | 98                            | duas vezes, `65535:0`         |

Tudo abaixo do 100 padrão: um caminho bom ganha de um rebaixado, e entre dois rebaixados ganha o menos ruim. **Com todos os caminhos ruins, o tráfego fica no melhor deles.** Dois rebaixados só trocam de lugar quando o segundo está melhor que o primeiro por mais que a histerese, durante o tempo de espera.

`65535:0` é a comunidade GRACEFUL_SHUTDOWN (RFC 8326), a que pede "prefira outra rota a esta": uma caixa Prisma - e todo FRR - na outra ponta baixa a rota para `local-preference 0` sozinha; outros fabricantes fazem isso com uma linha de política. Um roteador que ignore a comunidade ainda vê o AS path mais longo. **Um roteador de outro fabricante que ignore as duas coisas pode devolver o tráfego pelo caminho ruim**: cada ponta escolhe o caminho por onde manda.

* **Num hub que aceita as filiais por uma faixa de escuta**, o rebaixamento vale só para o que o hub aprende: o BGP não tem como mudar o que se anuncia a um vizinho de uma faixa sozinho. A própria filial mede o mesmo caminho e corrige o que o hub manda de volta. A tela diz isso embaixo do caminho.
* O rebaixamento é feito com route-maps que a caixa cria e que se leem no roteamento (`show bgp`), mas **não é configuração**: `show running-config` e `save` nunca os mostram, e um `commit` no meio de um rebaixamento não o desfaz.

## 3. Ver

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

* `show bgp ipv4 unicast <prefixo>`: a rota pelo caminho rebaixado com `localpref 99`.
* `show log kind quality`: cada rebaixamento, cada volta e cada troca de ordem, com o motivo; e "every measured path is bad; traffic stays on the best of them" quando todos estão ruins.
* SNMP: a tabela `prPathQualityTable` da PRISMA-ROUTING-MIB, e o template do Zabbix abre um problema para um caminho rebaixado.
* API: `ListTunnels` traz os números, o estado e o motivo; `TunnelConfig` as sentenças.

## O que custa e quanto demora

Medido em laboratório, com uma filial e um hub ligados por dois túneis sobre duas WANs, limites de perda 5 %, latência 60 ms e jitter 30 ms, `quality hold 5`:

| Mudança | O tráfego mudou de caminho depois de |
|---------|--------------------------------------|
| \+80 ms numa WAN | 10,7 s: 4,8 s até a média dos últimos 5 s passar de 60 ms, os 5 s de espera, e 0,9 s até o roteamento e o dataplane |
| a WAN de volta ao normal | 9,6 s                                |
| 10 % de perda numa WAN | de 8,7 a 19,1 s: 10 % de 50 sondas oscila, a média de 5 s às vezes cai abaixo de 5 % e a espera recomeça |
| as duas ruins, e a melhor passa a ser a pior | 10,2 s                               |

* **No limite**: com a latência posta de modo que a média passou de 60 ms em metade das leituras durante 90 s, o tráfego mudou de caminho **uma vez** e não voltou - a volta só acontece abaixo de 48 ms. Sem tempo de espera e sem histerese, oscila.
* **Precisão**: a sonda passa pelo Linux nas duas pontas, e mesmo assim ficou a menos de 2,1 ms da ida e volta medida pelo próprio dataplane, contra limites de dezenas de milissegundos.
* **Custo**: 1 % de um núcleo para três caminhos.

Depois de um reboot, todo caminho começa bom e é medido de novo.

# Como conferir

* `show quality` em cada ponta: todos os caminhos `good`, com números parecidos dos dois lados;
* `show tunnel tun0` mostra `STAMP` para um túnel até outra caixa Prisma e `ICMP echo` para um de outro fabricante;
* `show log kind quality` vazio num link estável - um caminho que entra e sai de rebaixamento pede um `quality hold` maior ou limites mais folgados.

# Ver também

* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — o desenho em que esta página se apoia
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — os túneis
* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a política de importação pela qual o rebaixamento passa
