# Mandar o registro de eventos para um syslog

Esta página mostra os comandos de `system` > `logging`, que mandam o registro de eventos da caixa para até quatro coletores syslog. A tarefa completa, com como conferir, está em [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX).


:::info
**Em poucas palavras:** `host <endereço>` dentro de `system` > `logging` manda os eventos (commits, reinícios, enlaces, BGP, BFD, logins...) para um syslog. Vale no `commit`. Por TCP, nada se perde se o coletor cair. Isto **não** é a exportação do CGNAT.

:::

# Exemplo

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```


1. `host 192.0.2.10` manda tudo, por UDP, para a porta 514.
2. `host 192.0.2.11 protocol tcp severity warning` manda, por TCP, só os eventos de nível `warning` ou mais graves.

O que vai é o mesmo que o `show log` mostra: commits, reinícios com a causa, enlaces, módulos, sessões BGP e BFD, pools sem bloco, logins.

# As opções de `host`

| Opção | Padrão | O que faz |
|-------|--------|-----------|
| `port <n>` | 514 em UDP, 601 em TCP | a porta do coletor |
| `protocol udp\|tcp` | `udp`  | UDP: um datagrama por evento. TCP: um fluxo, com o enquadramento por contagem de octetos (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (tudo) | o nível mínimo mandado: aquele e os mais graves |
| `source-address <endereço>` | o da rota | o endereço de origem |
| `vrf <nome>` | a tabela padrão | a VRF por onde sai; tem de ser um `vrf <nome> table <n>` da configuração |

* `no host <endereço>` para de mandar para ele.
* Um segundo `host` com o mesmo endereço substitui o primeiro.
* O coletor é um **endereço**, nunca um nome: uma caixa cujo DNS caiu é justamente a que mais precisa mandar os eventos.
* Vale no `commit`, sem reiniciar nada.

# O formato

Cada evento sai em RFC 5424, facility `daemon`, com o tipo do evento (`LINK`, `BGP`, `COMMIT`...) no MSGID e os campos como dados estruturados:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

# Nada se perde se o coletor TCP cair

Quem manda é o vigia de eventos da caixa, a partir do próprio `events.log`, que serve de fila. Cada destino guarda até onde já mandou, e o que esperou vai quando o coletor volta — sem repetir —, mesmo depois de reiniciar o vigia ou a caixa.


:::warning
**Não confunda com a exportação do CGNAT.** `nat` > `cgnat` > `logging syslog` manda os registros de quem usou qual porta pública, para ordem judicial, e continua igual. São duas configurações e dois fluxos separados — um não carrega as linhas do outro — e devem ir para coletores diferentes.

:::

# Como saber se deu certo

`show system logging` diz cada destino e se está chegando:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

# Próximo passo

* [A gerência numa VRF própria](/s/wiki/doc/a-gerencia-numa-vrf-propria-KpzpCMMQyY)
