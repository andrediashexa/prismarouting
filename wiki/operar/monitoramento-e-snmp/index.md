# Monitoramento e SNMP

O que a sua NMS enxerga deste CGNAT, e o que precisa ser feito para que a metade mais útil apareça. Para quem cuida do Zabbix, do LibreNMS ou equivalente.

Todo provedor já tem uma NMS, e é onde alguém de fato olha. Um CGNAT cuja única observabilidade é alguém logado na própria caixa é um CGNAT que ninguém acompanha até o cliente ligar.

# Habilitando o agente

```
configure
 snmp enabled yes
 snmp listen-address 10.0.0.1
 snmp port 161
 snmp enterprise-number 65535
 snmp community <comunidade-somente-leitura>
 snmp-user nms
  auth sha <passphrase>
  priv aes <passphrase>
  exit
 commit
 exit
save
```

| Linha | O que faz por você | Se ficar de fora |
|-------|--------------------|------------------|
| `snmp enabled yes` | liga o agente      | o agente fica desligado, que é o padrão |
| `snmp listen-address` | os endereços em que o agente atende, um ou mais, IPv4 e IPv6, separados por espaço | o agente escuta só em `127.0.0.1`, e nenhuma NMS de fora o alcança |
| `snmp port` | a porta UDP        | `161`            |
| `snmp enterprise-number` | o número sob o qual a MIB do Prisma é servida (ver abaixo) | vale o número do produto |
| `snmp community` | uma comunidade SNMPv2c, somente leitura | só o v3 consulta |
| `snmp-user` | um usuário SNMPv3, com `auth <sha\|md5>` e `priv <aes\|des>` | só o v2c consulta |

Qualquer uma dessas linhas volta ao padrão com `no` na frente — `no snmp enterprise-number` volta para o número do produto, `no snmp listen-address` volta para `127.0.0.1` (a partir da versão 0.143.2).

O `commit` recusa um agente ligado sem nenhuma comunidade e sem nenhum usuário v3: seria um agente que ninguém consegue consultar. E o agente é conferido pelo **efeito**: o arquivo é escrito, o serviço reinicia, e se ele não subir com a configuração nova a caixa devolve a anterior e diz isso no `commit`. No boot é diferente: o agente que não sobe (um `listen-address` que só existe depois que as interfaces sobem, por exemplo) vira um aviso, o resto da configuração é aplicado e o SNMP é tentado de novo com as interfaces de pé — uma caixa não deixa de subir por causa do SNMP.

A partir da versão 0.144.1 a caixa responde **só em SNMPv2c e SNMPv3**: uma consulta em SNMPv1, mesmo com a comunidade certa, fica sem resposta. O v1 não carrega contadores de 64 bits, então as portas do dataplane e os contadores da MIB do Prisma nem apareceriam para ele.

A configuração do SNMP carrega as comunidades, então só o **root** a lê. A partir da versão 0.147.4, uma sessão que não consegue lê-la (um administrador que não é root, por exemplo) avisa embaixo do `show running-config` que as linhas `snmp` são as da última configuração salva, e não as da caixa. Essa sessão não altera o SNMP e só grava um `save` com o SNMP da configuração salva — nunca desligado. Antes disso, um `save` feito na VTY desligava o SNMP no boot seguinte e apagava a comunidade.

O usuário v3 é criado com acesso somente leitura e exige autenticação **e** privacidade: configure as duas linhas, `auth` e `priv`. O `commit` também funciona dentro do bloco `snmp-user`, sem precisar sair dele.

A comunidade e as frases secretas do v3 são senhas que trafegam na rede, e são tratadas como tal: `show running-config` mostra `<set, not shown>` no lugar delas.

# Somente leitura, duas vezes

O arquivo de configuração do agente que a caixa gera contém só `rocommunity` e `rouser`, e **nunca** `rwcommunity`. Além disso, o próprio agente responde a todo SET com `not-writable`.

Configuração pertence à VTY, onde é validada, commitada e reversível. Um SET SNMP que reconfigura um CGNAT é uma parada a um erro de digitação de distância.

# Sem números velhos

Se o dataplane não está respondendo, o agente serve **nada** em vez dos valores que viu por último.


:::info
Um sistema de monitoramento que continua reportando os números de ontem durante uma pane **esconde** a pane; um que reporta uma lacuna a mostra. Por isso a verificação de vida roda a **cada** consulta, antes de o cache ser consultado. Os números em si ficam em cache por dez segundos: consultar mais rápido que isso devolve o mesmo valor.

:::

# O que é servido

O que o agente serve está dividido em três páginas:

| Página | O que traz |
|--------|------------|
| [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER) | os objetos do CGNAT, dos registros de conexão e da caixa |
| [As MIBs padrão que a caixa serve](/s/wiki/doc/as-mibs-padrao-que-a-caixa-serve-LiyNrMmdDb) | a caixa, as portas, BGP, OSPF e IS-IS, NAT, VRRP, LACP, IP-MIB e sensores |
| [Zabbix e o que o agente não serve](/s/wiki/doc/zabbix-e-o-que-o-agente-nao-serve-4iUgt9jGUN) | o template de Zabbix e a lista do que não é servido |

# Avisos: a caixa conta quando algo muda

A partir da versão 0.143.3, a caixa não espera a próxima consulta: ela **avisa** a NMS quando algo muda, para cada destino configurado:

```
configure
 snmp trap-host 10.0.0.9 community <comunidade>
 snmp trap-host 10.0.0.10 community <comunidade> inform
 commit
 exit
```

Cada destino recebe **trap**, a não ser que diga `inform` — o inform é confirmado pelo receptor e reenviado até ser. A comunidade do destino é tratada como senha: `show running-config` mostra `<set, not shown>`. `no snmp trap-host <endereço>` para de enviar para ele.

| Quando | Aviso |
|--------|-------|
| uma porta do dataplane cai ou volta | `linkDown`, `linkUp` |
| uma sessão BGP cai ou é estabelecida | `bgpBackwardTransition`, `bgpEstablished` |
| um vizinho OSPF muda de estado | `ospfNbrStateChange` |
| um roteador VRRP muda de estado | `vrrpStateChange`, com a interface, o VR ID e o estado |
| um pool chega a 90% dos blocos | `poolNearlyFull`, com o nome do pool |
| portas são recusadas | `portsRefused` |
| um transporte de registros conecta ou cai | `recordsTransportChange` |
| registros de conexão são perdidos | `recordsLost` |
| os membros ativos de um bundle mudam | `bundleMembersChange` |
| uma atualização deixou o dataplane antigo rodando | `dataplaneNotCurrent` |
| o self-test do boot falhou | `selfTestFailed` |
| um `commit confirmed` que ninguém confirmou foi revertido | `configReverted` |
| o tuning espera um reboot | `tuningBetweenPlans` |
| a trilha de configuração deixou de conferir | `auditTrailDamaged` |
| um pool fica sem nenhum bloco livre | `poolExhausted`, com o nome do pool (desde a 0.152.2) |
| o RX, a temperatura, a tensão, o bias ou o TX de um módulo passa de um limiar, ou volta | `transceiverStateChange`, com a porta e o nível (desde a 0.152.2) |
| um módulo entra, sai ou é trocado numa gaiola | `entConfigChange`, o aviso da própria ENTITY-MIB |
| uma sessão BFD cai ou volta | `bfdSessDown`, `bfdSessUp` da BFD-STD-MIB, com o índice da sessão e o diagnóstico (desde a 0.152.3) |
| disco, memória ou carga passam do limite | os avisos padrão do net-snmp |

Porta caída e sessão BGP caída já eram avisos padrão (`linkDown`/`linkUp` da IF-MIB e `bgpBackwardTransition` do bgpd), e por isso não ganharam um aviso próprio do produto: não chegam duas vezes. Login, commit e reinício **não** têm aviso: esses estão no `show log`, que [vai para um syslog](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) com `system` > `logging` e é acompanhado ao vivo com `monitor log`.

**Sessão BFD.** Os avisos são os da própria BFD-STD-MIB (RFC 7331): `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) quando a sessão cai e `bfdSessUp` (`.0.1`) quando volta. Cada um traz `bfdSessDiag` com o índice da sessão — o mesmo da tabela `bfdSessTable` que a caixa serve, então a NMS sabe qual linha consultar — e o diagnóstico: `1` é o tempo de detecção que estourou (o vizinho parou de responder), `3` é o vizinho avisando que derrubou a sessão. O BFD continua detectando a queda em milissegundos e tirando as rotas na hora; o aviso é que chega até 10 segundos depois, porque sai do mesmo vigia que registra a queda no `show log` e que lê o bfdd a cada 10 segundos. Uma sessão que caiu e voltou entre duas leituras não se perde: chegam os dois avisos. Cada sessão manda no máximo quatro avisos em cinco minutos; se ela ficar oscilando, a NMS recebe o estado final assim que a janela permite. `bfdNotificationsEnable` responde `true(1)` só enquanto os avisos estão sendo enviados de fato — com pelo menos um `snmp trap-host` configurado — e `false(2)` sem destino.

Os avisos com nome (`vrrpStateChange` e os demais) chegam como `mteTriggerFired` da DISMAN-EVENT-MIB, com o nome no campo `mteHotTrigger`, e ficam sob o mesmo número da MIB. A caixa confere cada condição a cada 30 ou 60 segundos, então o aviso chega até um minuto depois do evento — o tuning e a trilha, a cada cinco minutos.

# O que vale colocar em gráfico

| Métrica | Por que |
|---------|---------|
| assinantes em 90% do bloco (`prSubscribersNearFull`) | é o alarme adiantado; quando chega em 100% o cliente já ligou |
| porta recusada (`prPortRefusals`) | qualquer subida é assinante sem conseguir abrir conexão |
| ocupação do pool (`prPoolUtilisation`) acima de 80% | o pool está ficando sem blocos para entregar |
| assinantes do pool (`prPoolSubscribers`) perto de `prPoolGuaranteed` | o pool está perto do que consegue garantir |
| transporte ligado e **não conectado** (`prLogTransportConnected`) | os registros de conexão estão indo para o arquivo de spill |
| registros perdidos (`prLogTransportDropped`, `prLogIpfixDropped`) subindo | é um buraco no log de retenção |
| `prSystemDataplaneCurrent` falso | uma atualização esperando reboot |
| `prSessionsFit` perto de zero | sessões novas vão ser recusadas por falta de memória |
| o menor `prWorkerBlocksFree` perto de zero | a fatia de um worker vai começar a recusar assinantes, com bloco sobrando nos outros |
| `prVrrpState` mudando | houve troca de papel no HA |
| `prBundleActiveMembers` menor que `prBundleMembers` | o bundle está rodando com menos pernas do que tem |
| `prRadiusRefused` subindo | o BNG está mandando accounting que a caixa não aceita |
| pacotes não passados (`prPacketsDropped`) | subida súbita costuma ser mudança de configuração ou rota; `prDropTable` diz o motivo |
| sessões PPPoE no ar (`prBngSessionsActive`) caindo de uma vez | um enlace de acesso, o plano de controle, ou o RADIUS recusando os assinantes que voltam |
| Access-Request sem resposta (`prBngRadiusAuthTimeouts`) subindo | o servidor RADIUS, o caminho até ele, ou um segredo diferente |
| `prBngRadiusState` em `failed` | o servidor está sendo pulado; sem nenhum servidor vivo, ninguém entra |
| `prBngShaperDroppedBoxBuffers` subindo | assinantes perdendo pacotes que cabiam no plano: as filas ocupam todos os buffers que a caixa reserva para elas |

O mesmo se vê pela VTY, sem NMS:

```
show cgnat top                              quem está mais perto de encher o bloco
show cgnat pool                             quantos estão perto do fim, por faixa de uso
show cgnat drops                            o que não passou, e por quê
show cgnat memory                           quantas sessões ainda cabem na memória do CGNAT
show interface utilization <nome>           quanto está passando na porta, agora
```

`show interface utilization` amostra os contadores do dataplane várias vezes e mostra a taxa em bit/s de cada porta, recebendo e transmitindo, com um pequeno gráfico de barras das amostras daquela execução. Por padrão são 5 amostras a cada 2 segundos; `interval <segundos>` (0,1 a 60) e `count <n>` (1 a 120) mudam isso, e o nome da porta no fim limita a uma só:

```
show interface utilization interval 1 count 30 enp2s0
```

Onde o dataplane informa a velocidade do enlace, as barras e a porcentagem são da taxa de linha daquela porta. Onde não informa — toda interface virtual —, as barras são escaladas pela amostra mais alta da execução, e o rodapé diz isso em vez de inventar uma porcentagem. Ctrl-C encerra a amostragem antes do fim e mostra o que já foi medido. É a resposta para *"o enlace está cheio?"* sem esperar o gráfico da NMS fechar o intervalo — mas não guarda histórico entre uma execução e outra: histórico é trabalho da NMS.

# Como conferir

Da própria NMS, ou de qualquer máquina que alcance o `listen-address`:

```sh
snmpget -v2c -c <comunidade> <endereço> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <endereço> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
O agente respondendo os timeouts da RFC 4008 confirma que ele está de pé; os contadores da MIB do Prisma, sob `.1.3.6.1.4.1.67033.1`, mostram o CGNAT de onde alguém olha.

:::

Se o agente responde nada, verifique primeiro se o `listen-address` é um endereço que a NMS alcança, e depois se o dataplane está vivo (`show version`): com o dataplane parado, silêncio é resposta proposital, não falha do SNMP.

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — os mesmos números pela VTY
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — o que fazer quando `.4.0` e `.5.0` sobem
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a referência dos comandos `snmp`
* [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf) — os valores que a RFC 4008 expõe
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — leituras tipadas, telemetria e health check para um NMS
