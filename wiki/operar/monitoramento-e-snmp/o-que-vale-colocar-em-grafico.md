# O que vale colocar em gráfico

Esta página lista as métricas que antecipam problemas e merecem um gráfico ou alarme na NMS, e os comandos que mostram o mesmo pela VTY.


:::info
**Em poucas palavras:** vigie primeiro os assinantes perto de encher o bloco, as portas recusadas, a ocupação dos pools e os registros de conexão perdidos. Para uma resposta imediata, sem NMS, use `show cgnat ...` e `show interface utilization`.

:::

# As métricas

## CGNAT

| Métrica | Por que |
|---------|---------|
| assinantes em 90% do bloco (`prSubscribersNearFull`) | é o alarme adiantado; quando chega em 100% o cliente já ligou |
| porta recusada (`prPortRefusals`) | qualquer subida é assinante sem conseguir abrir conexão |
| ocupação do pool (`prPoolUtilisation`) acima de 80% | o pool está ficando sem blocos para entregar |
| assinantes do pool (`prPoolSubscribers`) perto de `prPoolGuaranteed` | o pool está perto do que consegue garantir |
| `prSessionsFit` perto de zero | sessões novas vão ser recusadas por falta de memória |
| o menor `prWorkerBlocksFree` perto de zero | a fatia de um worker vai começar a recusar assinantes, com bloco sobrando nos outros |

## Registros de conexão (log)

| Métrica | Por que |
|---------|---------|
| transporte ligado e **não conectado** (`prLogTransportConnected`) | os registros de conexão estão indo para o arquivo de spill (o arquivo local de espera) |
| registros perdidos (`prLogTransportDropped`, `prLogIpfixDropped`) subindo | é um buraco no log de retenção |

## A caixa, o HA e as portas

| Métrica | Por que |
|---------|---------|
| `prSystemDataplaneCurrent` falso | uma atualização esperando reboot |
| `prVrrpState` mudando | houve troca de papel no HA |
| `prBundleActiveMembers` menor que `prBundleMembers` | o bundle está rodando com menos pernas do que tem |
| pacotes por segundo de uma porta (`prInterfacePpsIn`, `prInterfacePpsOut`) subindo sem os bits subirem | é a cara de um ataque de pacotes pequenos: enche a placa ou um worker com pouco tráfego |
| bytes entre os processadores (`prProcessorLinkSent`) altos | a placa está num processador e o worker ou a memória no outro |
| pacotes não passados (`prPacketsDropped`) | subida súbita costuma ser mudança de configuração ou rota; `prDropTable` diz o motivo |

## PPPoE e RADIUS

| Métrica | Por que |
|---------|---------|
| `prRadiusRefused` subindo | o BNG está mandando accounting que a caixa não aceita |
| sessões PPPoE no ar (`prBngSessionsActive`) caindo de uma vez | um enlace de acesso, o plano de controle, ou o RADIUS recusando os assinantes que voltam |
| Access-Request sem resposta (`prBngRadiusAuthTimeouts`) subindo | o servidor RADIUS, o caminho até ele, ou um segredo diferente |
| `prBngRadiusState` em `failed` | o servidor está sendo pulado; sem nenhum servidor vivo, ninguém entra |
| `prBngShaperDroppedBoxBuffers` subindo | assinantes perdendo pacotes que cabiam no plano: as filas ocupam todos os buffers que a caixa reserva para elas |

# O mesmo pela VTY, sem NMS

```
show cgnat top                              quem está mais perto de encher o bloco
show cgnat pool                             quantos estão perto do fim, por faixa de uso
show cgnat drops                            o que não passou, e por quê
show cgnat memory                           quantas sessões ainda cabem na memória do CGNAT
show interface utilization <nome>           quanto está passando na porta, agora
```

## O enlace está cheio? `show interface utilization`

`show interface utilization` amostra os contadores do dataplane várias vezes e mostra a taxa em bit/s de cada porta, recebendo e transmitindo, com um pequeno gráfico de barras das amostras daquela execução.

* Por padrão são 5 amostras a cada 2 segundos.
* `interval <segundos>` (0,1 a 60) e `count <n>` (1 a 120) mudam isso.
* O nome da porta no fim limita a uma só:

```
show interface utilization interval 1 count 30 enp2s0
```

Como ler:

* Onde o dataplane informa a velocidade do enlace, as barras e a porcentagem são da taxa de linha daquela porta.
* Onde não informa (toda interface virtual), as barras são escaladas pela amostra mais alta da execução, e o rodapé diz isso em vez de inventar uma porcentagem.
* Ctrl-C encerra a amostragem antes do fim e mostra o que já foi medido.

É a resposta para *"o enlace está cheio?"* sem esperar o gráfico da NMS fechar o intervalo. Mas não guarda histórico entre uma execução e outra: histórico é trabalho da NMS.

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a visão geral
* [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER) — o que cada objeto significa
* [Zabbix e o que o agente não serve](/s/wiki/doc/zabbix-e-o-que-o-agente-nao-serve-4iUgt9jGUN) — o template que já vigia isso
