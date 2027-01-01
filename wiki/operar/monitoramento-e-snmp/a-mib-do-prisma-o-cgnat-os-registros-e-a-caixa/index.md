# A MIB do Prisma: o CGNAT, os registros e a caixa

Esta página apresenta a MIB própria do produto, a **PRISMA-ROUTING-MIB**, e como carregá-la na NMS. Os objetos estão detalhados nas páginas-filhas. Faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).


:::info
**Em poucas palavras:** o que **não tem OID padrão** (pools do CGNAT, descartes, transporte dos registros de conexão, versão do dataplane, estado da caixa, PPPoE) está na PRISMA-ROUTING-MIB, sob `.1.3.6.1.4.1.67033.1`. `show snmp mib` entrega o arquivo pronto para a NMS.

:::

# Carregar a MIB na NMS

A partir da versão 0.143.4, a MIB é servida sem nenhuma configuração além de ligar o SNMP.


1. Gere o arquivo na própria caixa, com o número já preenchido:

   ```
   show snmp mib
   ```
2. Salve a saída como `PRISMA-ROUTING-MIB.txt`.
3. Carregue na NMS. A partir daí, em vez de números, a NMS mostra os nomes: `prPoolUtilisation`, `prLogTransportConnected` e assim por diante.


:::info
**O número é o do Prisma na IANA: 67033.** Até a 0.149.12, a MIB ficava sob o 32473, que a IANA reserva para documentação e exemplos (RFC 5612), porque o produto ainda não tinha número próprio. Desde a 0.149.13 ela fica sob o 67033, sem nada a configurar, e nada abaixo dele mudou de lugar: quem consulta `.1.3.6.1.4.1.32473` passa a consultar `.1.3.6.1.4.1.67033`, com os mesmos números abaixo. Basta carregar de novo na NMS o arquivo que `show snmp mib` imprimir. Quem preferir pode usar o número da própria organização com `snmp enterprise-number <número>`; `no snmp enterprise-number` volta para o do produto.

:::

# Os totais da caixa

Ficam nos mesmos OIDs de sempre, então uma NMS já configurada continua funcionando:

| OID sob `.1.3.6.1.4.1.<PEN>.1` | Objeto | Significado |
|------------------------------|--------|-------------|
| `.1.0`                       | `prSubscribers` | assinantes segurando um bloco agora |
| `.2.0`                       | `prPortsInUse` | portas alocadas somando todos eles |
| `.3.0`                       | `prPortsHeld` | portas contidas nos blocos atualmente segurados |
| `.4.0`                       | `prSubscribersNearFull` | assinantes em 90% ou mais do bloco |
| `.5.0`                       | `prPortRefusals` | portas recusadas desde que o dataplane subiu |
| `.6.0`                       | `prPacketsDropped` | pacotes que o CGNAT não deixou passar desde que subiu |

`<PEN>` é o número da organização: 67033, ou o que você definiu em `snmp enterprise-number`.


:::warning
**A partir da versão 0.143.0,** `**.1.0**` **a** `**.4.0**` **chegam como Gauge, e** `**.5.0**` **e** `**.6.0**` **como Counter.** Antes, os seis chegavam como Counter, e uma NMS que calcula taxa desenhava cada descida como um pico falso de "estouro de contador". Se a sua NMS guardou esses itens como contador, troque para medidor (gauge). E `.5.0` agora é um contador de verdade: soma todas as recusas desde que o dataplane subiu, e não só as dos assinantes que ainda seguram bloco.

:::

Os números do CGNAT são mantidos pelo próprio dataplane no momento em que mudam, e o agente lê tudo de uma vez: consultar a caixa não custa uma varredura dos assinantes, por maior que ela seja.

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [Pools e descartes](/s/wiki/doc/pools-e-descartes-KNaIAeWyRr) | `prPoolTable`, `prDropTable` e `prSessions` |
| [Registros de conexão, capacidade e HA](/s/wiki/doc/registros-de-conexao-capacidade-e-ha-NJh912Wuzp) | o transporte dos registros, a versão do dataplane, a memória, os workers, VRRP, LACP, identidade e RADIUS |
| [O estado da caixa: tuning, self-test, commits e trilha](/s/wiki/doc/o-estado-da-caixa-tuning-self-test-commits-e-trilha-9V9b15gvJG) | se a caixa subiu como planejado e se a configuração está salva e íntegra |
| [Os módulos ópticos: prTransceiver](/s/wiki/doc/os-modulos-opticos-prtransceiver-JXxBF0gmg1) | potência, temperatura e identidade de cada módulo, em dBm |
| [PPPoE e o shaper: prBng](/s/wiki/doc/pppoe-e-o-shaper-prbng-80jCQYtCNH) | sessões, servidores RADIUS, CoA e as filas por sessão |

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
* [O que vale colocar em gráfico](/s/wiki/doc/o-que-vale-colocar-em-grafico-9Ms8f2MbUb) — quais destes objetos merecem alarme
