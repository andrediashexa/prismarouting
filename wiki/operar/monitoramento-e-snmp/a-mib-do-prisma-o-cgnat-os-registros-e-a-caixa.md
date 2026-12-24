# A MIB do Prisma: o CGNAT, os registros e a caixa

A MIB própria do produto, objeto por objeto. Esta página faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

## A MIB do Prisma: o CGNAT, os registros de conexão e a caixa

O que **não tem OID padrão** — os pools do CGNAT, os descartes, o transporte dos registros de conexão, a versão que o dataplane está rodando — está na **PRISMA-ROUTING-MIB**, a MIB do próprio produto. A partir da versão 0.143.4 ela é servida sem nenhuma configuração além de ligar o SNMP, e a própria caixa entrega o arquivo pronto, com o número já preenchido:

```
show snmp mib
```

Salve a saída como `PRISMA-ROUTING-MIB.txt` e carregue na NMS: a partir daí, em vez de números, a NMS mostra os nomes — `prPoolUtilisation`, `prLogTransportConnected` e assim por diante.


:::info
**O número é o do Prisma na IANA: 67033.** Até a 0.149.12 a MIB ficava sob o 32473, que a IANA reserva para documentação e exemplos (RFC 5612), porque o produto ainda não tinha número próprio. Desde a 0.149.13 ela fica sob o 67033, sem nada a configurar, e nada abaixo dele mudou de lugar: quem consulta `.1.3.6.1.4.1.32473` passa a consultar `.1.3.6.1.4.1.67033`, com os mesmos números abaixo, e basta carregar de novo na NMS o arquivo que `show snmp mib` imprimir. Quem preferir pode usar o número da própria organização com `snmp enterprise-number <número>`; `no snmp enterprise-number` volta para o do produto.

:::

### Os totais da caixa

Nos mesmos OIDs de sempre, então uma NMS já configurada continua funcionando:

| OID sob `.1.3.6.1.4.1.<PEN>.1` | Objeto | Significado |
|------------------------------|--------|-------------|
| `.1.0`                       | `prSubscribers` | assinantes segurando um bloco agora |
| `.2.0`                       | `prPortsInUse` | portas alocadas somando todos eles |
| `.3.0`                       | `prPortsHeld` | portas contidas nos blocos atualmente segurados |
| `.4.0`                       | `prSubscribersNearFull` | assinantes em 90% ou mais do bloco |
| `.5.0`                       | `prPortRefusals` | portas recusadas desde que o dataplane subiu |
| `.6.0`                       | `prPacketsDropped` | pacotes que o CGNAT não deixou passar desde que subiu |


:::info
**A partir da versão 0.143.0,** `**.1.0**` **a** `**.4.0**` **chegam como Gauge, e** `**.5.0**` **e** `**.6.0**` **como Counter** — antes os seis chegavam como Counter, e uma NMS que calcula taxa desenhava cada descida como um pico falso de "estouro de contador". Se a sua NMS guardou esses itens como contador, troque para medidor (gauge). E `.5.0` agora é um contador de verdade: soma todas as recusas desde que o dataplane subiu, e não só as dos assinantes que ainda seguram bloco.

:::

### Os pools

Uma linha por pool, em `prPoolTable` (`.10.1.1.<coluna>.<pool>`):

| Objeto | O que traz |
|--------|------------|
| `prPoolName`, `prPoolMode` | o nome e o modo: `deterministic(1)` ou `dynamic(2)`, que é o pool BPA — a MIB guarda a palavra antiga, e o número não mudou |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | o tamanho do bloco e quantos endereços de assinante e públicos o pool tem |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | quantos blocos o pool entrega, quantos assinantes ele comporta no teto e quantos ele **garante** em qualquer worker — é por este que se dimensiona |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | quantos assinantes e blocos estão em uso agora, e a porcentagem de blocos entregues |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | sessões abertas, portas alocadas e assinantes em 90% ou mais |
| `prPoolRefusals` | portas recusadas desde que o pool foi criado |
| `prPoolBlocksFree`, `prPoolPortsFree` | o que ainda **resta para entregar**: blocos que nenhum assinante tem, e as portas deles. Bloco em hold-down ainda conta como em uso, e a reserva não entra. Portas ociosas dentro de um bloco que o assinante já tem não são portas livres |

Os descartes ficam em `prDropTable` (`.10.2`), uma linha por motivo, com o nó e o motivo nas mesmas palavras de `show cgnat drops`; o total de sessões da caixa, em `prSessions` (`.10.3.0`).

### Os registros de conexão e a caixa

| Objeto | O que traz |
|--------|------------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | o IPFIX por UDP: ligado, registros emitidos, e eventos sem coletor para onde ir |
| `prLogTransportTable` (`.11.10`) | os fluxos confiáveis — IPFIX por TCP (1) e syslog (2): ligado, **conectado**, registros, enviados, derramados no arquivo de spill, **perdidos**, e quantas vezes reconectou |
| `prSystemRelease`, `prSystemDataplaneBuild` | a versão instalada e a do dataplane que está rodando |
| `prSystemDataplaneCurrent` | se as duas são a mesma. **Falso depois de uma atualização, até o próximo reboot ou** `**system dataplane restart**`: a caixa segue encaminhando com a versão antiga, e um `commit` que precisa da nova é recusado |
| `prSystemDataplaneUptime` | há quanto tempo o dataplane roda. Mais novo que o uptime da caixa é um dataplane que reiniciou sem ela |

### Capacidade, workers, HA, LACP e identidade

A partir da versão 0.143.1:

| Objeto | O que traz |
|--------|------------|
| `prSessionsFit` | quantas sessões ainda cabem na memória do CGNAT — o mesmo número de `show cgnat memory`. Em zero, sessões novas são recusadas |
| `prWorkerTable` | assinantes, sessões e portas de cada thread do dataplane, e em `prWorkerBlocksFree` os blocos que ainda restam na fatia daquele worker. O assinante só tira bloco da fatia do seu worker, então um worker em zero recusa os seus mesmo com `prPoolBlocksFree` positivo: alarme no **menor** `prWorkerBlocksFree` |
| `prBlocksFree`, `prPortsFree` | os mesmos dois números, somados sobre todos os pools |
| `prVrrpTable` | cada roteador VRRP: interface, VR ID, a prioridade anunciada agora e o estado — `master`, `backup`, `init`. Mudança de estado é uma troca de papel |
| `prBundleTable` | cada bundle LACP: quantos membros configurados e quantos **carregando tráfego** |
| `prIdentityEntries`, `prIdentityReadAt` | quantos assinantes a tabela de identidade nomeia, e quando ela foi lida |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | o accounting RADIUS vindo do BNG. Recusa costuma ser segredo diferente entre o BNG e a caixa |

Os números do CGNAT são mantidos pelo próprio dataplane no momento em que mudam, e o agente lê tudo de uma vez: consultar a caixa não custa uma varredura dos assinantes, por maior que ela seja.

### O estado da própria caixa: tuning, self-test, commits e trilha

A partir da versão 0.147.1:

| Objeto | O que traz |
|--------|------------|
| `prTuningState` | `tuned` (o kernel tem o que o tuner pediu), `betweenPlans` (a caixa roda com menos workers que o planejado até o próximo reboot) ou `firstBoot` (configuração conservadora até o reboot) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers agora e no próximo boot |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPUs isoladas agora e as que o tuner pediu |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reservadas agora e as pedidas. Menos que o pedido é memória do dataplane menor que a planejada |
| `prSelfTestVerdict` | o veredito do self-test do boot: `ready`, `readyWithWarnings`, `notForwarding` (saudável, mas sem interface para encaminhar) ou `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | falhas, avisos e quando rodou |
| `prConfigCommits` | configurações aplicadas desde o boot (commits, o carregamento do boot, rollbacks, reversões) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | quando e quem aplicou a última — `boot` para o carregamento do boot, `confirm-expired` para uma reversão |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | um `commit confirmed` esperando confirmação, e quando a caixa reverte se ninguém confirmar |
| `prConfigConfirmReverts` | `commit confirmed` que ninguém confirmou e a caixa reverteu — quase sempre uma mudança que derrubou a sessão de quem a fez |
| `prConfigRollbacks` | rollbacks para uma revisão anterior |
| `prConfigSavedDiffers` | a configuração em uso não está salva: um reboot voltaria sem as mudanças. Falta um `save` |
| `prAuditState` | a trilha de configuração: `intact`, `empty`, `broken` (entrada alterada ou removida do meio), `truncated` (removidas do fim) ou `incomplete` (escritas que falharam) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | as entradas, a última e seu SHA-256, e as perdidas. **Guarde o digest na NMS**: uma trilha reescrita do zero ainda confere, e só a cabeça guardada fora da caixa mostra a diferença |

O tuning, o self-test e os commits continuam respondendo com o dataplane parado — é justamente a caixa cujo dataplane não subiu que precisa deles. Os contadores recomeçam a cada boot. Um grupo que a caixa ainda não tem (o self-test não rodou, nenhuma configuração aplicada desde o boot) simplesmente não aparece, em vez de aparecer zerado.

### Os módulos ópticos das portas

A partir da versão 0.151.15, `prTransceiver` traz o módulo de cada porta — o que `show interface transceiver` mostra, decodificado pelo mesmo código. Duas tabelas, sob o **ifIndex da porta na IF-MIB**: uma por módulo e uma por faixa óptica (uma num SFP, quatro num QSFP).

| Objeto | O que traz |
|--------|------------|
| `prXcvrStatus` | `ddm` (módulo com diagnóstico), `noDdm`, `copper`, `absent` (gaiola vazia) ou `unreadable` (o driver não lê módulo) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | a identidade; um número de série novo é um módulo trocado |
| `prXcvrTemperature`, `prXcvrVoltage` | em centésimos de grau e em milivolts, com os quatro limites do módulo ao lado |
| `prXcvrState` | o pior nível de qualquer leitura do módulo: `normal`, `warning`, `alarm`, ou `unknown` quando ele não grava limites |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | em centésimos de dBm, com os limites ao lado e o nível de cada uma (`prXcvrLaneRxLevel`). **Sem luz (0 mW) é -4000**, -40,00 dBm |
| `prXcvrLaneBias` | a corrente do laser, em microampères |

Um valor que o módulo não dá, e os limites de quem não tem limites, **não aparecem** — não aparecem zerados. Os mesmos módulos estão também na ENTITY-MIB e na ENTITY-SENSOR-MIB, descritas acima; esta tabela fica, em dBm, a unidade que o switch do outro lado mostra, e é nela que estão os alarmes ópticos do template do Zabbix.

Até a versão 0.155.2, um `snmpget` desta tabela e de `prSensorThresholdTable` respondia *No Such Instance*, embora o `snmpwalk` funcionasse — e o Zabbix consulta com GET, então os itens ópticos do template ficavam sem valor. A partir da 0.155.3 os dois respondem ao GET; a atualização ajusta o `snmpd.conf` e reinicia o snmpd sozinha.

### O PPPoE: sessões, servidores RADIUS e CoA

A partir da versão 0.155.3, `prBng` (`.1.22`) traz o plano de controle do PPPoE — o mesmo `show stat` do accel-ppp que o `show pppoe summary` lê, com os contadores que a caixa acrescenta a ele.

| Objeto | O que traz |
|--------|------------|
| `prBngState` | `running`, `stopped` (PPPoE configurado e o plano de controle parado: ninguém consegue discar), `notConfigured`, ou `noContainers` (caixa que roda o dataplane como unidades do systemd) |
| `prBngUptime` | há quanto tempo o plano de controle está no ar: os contadores abaixo contam a partir daí |
| `prBngSessionsActive`, `prBngSessionsStarting` | sessões no ar, e sessões em negociação. `prBngSessionsActive` é sempre `prBngSessionsStarted` menos `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sessões que subiram, e que caíram depois de subir |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | os CoA e os Disconnect (RFC 5176) respondidos com ACK e com NAK |
| `prBngDaeDropped` | os pedidos de CoA ou Disconnect que não tiveram resposta nenhuma: origem que não é um `dynamic-authorization client`, ou segredo errado |
| `prBngRadiusTable` (`.1.22.20`) | uma linha por servidor de `aaa radius`, indexada pelo endereço: o estado (`active` ou `failed`, durante o `dead-time`), os Access-Request enviados, os **Access-Accept**, os **Access-Reject**, os sem resposta no `timeout`, e o mesmo para o accounting |

Os contadores **recomeçam do zero quando o plano de controle reinicia** — um commit que muda o bloco `pppoe`, ou uma queda —, e `prBngUptime` mostra quando foi. Numa caixa **sem PPPoE**, `prBngState` diz `notConfigured`, os contadores ficam em zero e a tabela de servidores fica vazia: a caixa responde, não dá erro. Um Access-Reject é a resposta do servidor — senha errada, assinante desconhecido ou suspenso —, por isso o template coleta e não alarma; o que alarma é servidor sem responder.

### O shaper do PPPoE: a fila de cada sessão

`prBngShaper` (`.1.22.30`) traz os totais da caixa das filas por sessão do PPPoE — o shaper que, por padrão, aplica o plano de download (veja *Fila ou descarte* em [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O)).

| Objeto | O que traz |
|--------|------------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | o que aplica o plano em cada sentido: `shaper` (o que passa do plano espera na fila), `policer` (o que passa do plano é descartado), ou `notConfigured` sem PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sessões com o download, e com o upload, passando pelo shaper agora |
| `prBngShaperQueues` | filas com pacotes esperando agora: assinantes mandando mais que o plano neste momento |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | pacotes, e bytes, esperando em todas as filas agora |
| `prBngShaperPassed`, `prBngShaperDelayed` | pacotes dentro do plano, que passaram direto, e acima do plano, que esperaram e saíram |
| `prBngShaperDroppedQueueFull` | descartados com a fila da sessão cheia: o assinante passou do plano por mais tempo do que a fila guarda — é para isso que existe o plano |
| `prBngShaperDroppedCodel` | descartados pelo CoDel: o jeito de avisar uma conexão TCP para baixar ao plano |
| `prBngShaperDroppedBoxBuffers` | descartados porque as filas, juntas, já ocupavam todos os buffers que a caixa reserva para elas: falta da caixa, não do plano |
| `prBngShaperOctets` | bytes que saíram pelo shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | buffers do dataplane ocupados pelas filas agora, e o máximo que elas podem ocupar: um quarto do total, dividido entre os workers |

Os contadores são da caixa inteira, os dois sentidos somados, e **não voltam para trás quando uma sessão cai**: o dataplane soma o que a sessão contou a um total antes de apagá-la. Eles recomeçam do zero só quando o dataplane reinicia (`prSystemDataplaneUptime` mostra quando) — um reinício do plano de controle do PPPoE não os zera. Uma sessão sozinha não tem linha no SNMP: com 16.000 sessões, uma tabela por sessão custaria ao agente cerca de um segundo por consulta. Para uma sessão, use `show pppoe session <id>`.

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
