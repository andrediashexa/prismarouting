# PPPoE e o shaper: prBng

Esta página descreve `prBng`, a parte da MIB do Prisma com o plano de controle do PPPoE, os servidores RADIUS, os pedidos de CoA e as filas por sessão do shaper.


:::info
**Em poucas palavras:** desde a 0.155.3. `prBngState` diz se o PPPoE está rodando; `prBngRadiusTable` traz cada servidor RADIUS; `prBngShaper` traz as filas. Alarme em servidor sem responder, não em Access-Reject. Os contadores do PPPoE recomeçam quando o plano de controle reinicia.

:::

# O PPPoE: sessões, servidores RADIUS e CoA

`prBng` (`.1.22`) traz o plano de controle do PPPoE: o mesmo `show stat` do accel-ppp que o `show pppoe summary` lê, com os contadores que a caixa acrescenta a ele.

* **RADIUS** é o servidor que confere usuário e senha do assinante e diz qual plano ele tem.
* **CoA** e **Disconnect** (RFC 5176) são pedidos que o RADIUS manda para mudar o plano ou derrubar uma sessão já conectada.

| Objeto | O que traz |
|--------|------------|
| `prBngState` | `running`, `stopped` (PPPoE configurado e o plano de controle parado: ninguém consegue discar), `notConfigured`, ou `noContainers` (caixa que roda o dataplane como unidades do systemd) |
| `prBngUptime` | há quanto tempo o plano de controle está no ar: os contadores abaixo contam a partir daí |
| `prBngSessionsActive`, `prBngSessionsStarting` | sessões no ar, e sessões em negociação. `prBngSessionsActive` é sempre `prBngSessionsStarted` menos `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sessões que subiram, e que caíram depois de subir |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | os CoA e os Disconnect respondidos com ACK e com NAK |
| `prBngDaeDropped` | os pedidos de CoA ou Disconnect que não tiveram resposta nenhuma: origem que não é um `dynamic-authorization client`, ou segredo errado |
| `prBngRadiusTable` (`.1.22.20`) | uma linha por servidor de `aaa radius`, indexada pelo endereço: o estado (`active` ou `failed`, durante o `dead-time`), os Access-Request enviados, os **Access-Accept**, os **Access-Reject**, os sem resposta no `timeout`, e o mesmo para o accounting |

Como ler:

* Os contadores **recomeçam do zero quando o plano de controle reinicia** (um commit que muda o bloco `pppoe`, ou uma queda). `prBngUptime` mostra quando foi.
* Numa caixa **sem PPPoE**, `prBngState` diz `notConfigured`, os contadores ficam em zero e a tabela de servidores fica vazia: a caixa responde, não dá erro.
* Um **Access-Reject** é a resposta do servidor (senha errada, assinante desconhecido ou suspenso). Por isso o template coleta e não alarma; o que alarma é servidor sem responder.

# O shaper: a fila de cada sessão

`prBngShaper` (`.1.22.30`) traz os totais da caixa das filas por sessão do PPPoE. É o **shaper** que, por padrão, aplica o plano de download: o que passa do plano espera numa fila em vez de ser descartado (veja *Fila ou descarte* em [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O)).

| Objeto | O que traz |
|--------|------------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | o que aplica o plano em cada sentido: `shaper` (o que passa do plano espera na fila), `policer` (o que passa do plano é descartado), ou `notConfigured` sem PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sessões com o download, e com o upload, passando pelo shaper agora |
| `prBngShaperQueues` | filas com pacotes esperando agora: assinantes mandando mais que o plano neste momento |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | pacotes, e bytes, esperando em todas as filas agora |
| `prBngShaperPassed`, `prBngShaperDelayed` | pacotes dentro do plano, que passaram direto, e acima do plano, que esperaram e saíram |
| `prBngShaperDroppedQueueFull` | descartados com a fila da sessão cheia: o assinante passou do plano por mais tempo do que a fila guarda. É para isso que existe o plano |
| `prBngShaperDroppedCodel` | descartados pelo CoDel: o jeito de avisar uma conexão TCP para baixar ao plano |
| `prBngShaperDroppedBoxBuffers` | descartados porque as filas, juntas, já ocupavam todos os buffers que a caixa reserva para elas: falta da caixa, não do plano |
| `prBngShaperOctets` | bytes que saíram pelo shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | buffers do dataplane ocupados pelas filas agora, e o máximo que elas podem ocupar: um quarto do total, dividido entre os workers |

Como ler:

* Os contadores são da caixa inteira, os dois sentidos somados, e **não voltam para trás quando uma sessão cai**: o dataplane soma o que a sessão contou a um total antes de apagá-la.
* Eles recomeçam do zero só quando o **dataplane** reinicia (`prSystemDataplaneUptime` mostra quando). Um reinício do plano de controle do PPPoE não os zera.
* Uma sessão sozinha não tem linha no SNMP: com 16.000 sessões, uma tabela por sessão custaria ao agente cerca de um segundo por consulta. Para uma sessão, use `show pppoe session <id>`.

# Ver também

* [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER) — a visão geral
* [Os alarmes do template de Zabbix](/s/wiki/doc/os-alarmes-do-template-de-zabbix-X1zzMbwvBg) — os alarmes de PPPoE e do shaper
