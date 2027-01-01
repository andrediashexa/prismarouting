# Avisos: a caixa conta quando algo muda

Esta página mostra como fazer a caixa avisar a NMS quando algo muda, sem esperar a próxima consulta, e lista os avisos que ela envia.


:::info
**Em poucas palavras:** configure um `snmp trap-host` por destino. A caixa envia **traps** (sem confirmação) ou **informs** (confirmados e reenviados). Avisos com nome chegam até um minuto depois do evento; login, commit e reinício ficam no log, não em avisos.

:::

# Configurar os destinos

A partir da versão 0.143.3, a caixa **avisa** a NMS quando algo muda, para cada destino configurado.


1. Acrescente um destino por linha:

   ```
   configure
    snmp trap-host 10.0.0.9 community <comunidade>
    snmp trap-host 10.0.0.10 community <comunidade> inform
    commit
    exit
   ```
2. Escolha o tipo. Cada destino recebe **trap**, a não ser que diga `inform`. O inform é confirmado pelo receptor e reenviado até ser.

* A comunidade do destino é tratada como senha: `show running-config` mostra `<set, not shown>`.
* `no snmp trap-host <endereço>` para de enviar para ele.

# Os avisos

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

## O que não tem aviso próprio

* **Porta caída e sessão BGP caída** já eram avisos padrão (`linkDown`/`linkUp` da IF-MIB e `bgpBackwardTransition` do bgpd). Por isso não ganharam um aviso próprio do produto: não chegam duas vezes.
* **Login, commit e reinício** não têm aviso. Eles estão no `show log`, que [vai para um syslog](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) com `system` > `logging` e é acompanhado ao vivo com `monitor log`.

## Quanto tempo o aviso demora

Os avisos com nome (`vrrpStateChange` e os demais) chegam como `mteTriggerFired` da DISMAN-EVENT-MIB, com o nome no campo `mteHotTrigger`, e ficam sob o mesmo número da MIB. A caixa confere cada condição a cada 30 ou 60 segundos, então o aviso chega **até um minuto** depois do evento. O tuning e a trilha são conferidos a cada cinco minutos.

# Sessão BFD

O **BFD** é um protocolo que detecta em milissegundos se o vizinho parou de responder. Os avisos são os da própria BFD-STD-MIB (RFC 7331):

* `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) quando a sessão cai;
* `bfdSessUp` (`.0.1`) quando volta.

Cada um traz `bfdSessDiag` com o índice da sessão (o mesmo da tabela `bfdSessTable` que a caixa serve, então a NMS sabe qual linha consultar) e o diagnóstico:

| Diagnóstico | Significa |
|-------------|-----------|
| `1`         | o tempo de detecção estourou: o vizinho parou de responder |
| `3`         | o vizinho avisou que derrubou a sessão |

Comportamento que você deve conhecer:

* O BFD continua detectando a queda em milissegundos e tirando as rotas na hora. O **aviso** é que chega até 10 segundos depois, porque sai do mesmo vigia que registra a queda no `show log` e que lê o bfdd a cada 10 segundos.
* Uma sessão que caiu e voltou entre duas leituras não se perde: chegam os dois avisos.
* Cada sessão manda no máximo quatro avisos em cinco minutos. Se ela ficar oscilando, a NMS recebe o estado final assim que a janela permite.
* `bfdNotificationsEnable` responde `true(1)` só enquanto os avisos estão sendo enviados de fato (com pelo menos um `snmp trap-host` configurado), e `false(2)` sem destino.

# Como saber se deu certo

Derrube e religue uma porta de teste do dataplane: o receptor de traps da NMS deve receber `linkDown` e depois `linkUp`.

# Próximo passo

[O que vale colocar em gráfico](/s/wiki/doc/o-que-vale-colocar-em-grafico-9Ms8f2MbUb)
