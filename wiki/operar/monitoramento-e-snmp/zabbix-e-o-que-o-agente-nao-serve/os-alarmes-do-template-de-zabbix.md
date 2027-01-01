# Os alarmes do template de Zabbix

Esta página lista os alarmes que já vêm prontos no template de Zabbix da caixa e as macros com que você ajusta os limites no host.


:::info
**Em poucas palavras:** os limites são **macros do template**, ajustáveis por host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` e as demais. Para silenciar uma porta que pode ficar fora, use `{$IFCONTROL:"<nome da porta>"}` = 0.

:::

# Rede, CGNAT e registros

* porta administrativamente ligada e operacionalmente fora;
* porta acima de 90% da velocidade ou com erros;
* pool acima de 80% e de 95% dos blocos;
* assinantes perto de esgotar as portas, e portas recusadas;
* memória do CGNAT acabando;
* vizinho BGP fora de *established*, vizinho OSPF que não chega a *full*, adjacência IS-IS fora de *up*;
* troca de estado do VRRP;
* bundle LACP com menos membros ativos que configurados;
* a FIB perdendo metade das rotas em uma hora;
* registros de conexão perdidos ou transporte desconectado.

# A própria caixa

* dataplane rodando a versão antiga depois de uma atualização;
* o dataplane reiniciado sem a caixa, e a caixa sem responder SNMP;
* self-test do boot que falhou;
* caixa saudável sem nada para encaminhar;
* `commit confirmed` esperando confirmação ou revertido;
* mudanças sem `save` há uma hora;
* trilha de configuração que não confere;
* menos hugepages que o pedido;
* tuning esperando reboot;
* caixa reiniciada;
* accounting RADIUS recusado.

# Módulos ópticos (desde a 0.151.15)

* potência de RX abaixo do aviso baixo ou acima do aviso alto **do próprio módulo**;
* temperatura alta;
* qualquer leitura além de um limite de alarme.

Macros:

| Macro | Para quê |
|-------|----------|
| `{$PRISMA.XCVR.RX.MIN}` e `{$PRISMA.XCVR.RX.MAX}` (dBm) | disparam ao lado dos limites do módulo, para vigiar um nível que o módulo não vigia |
| `{$PRISMA.XCVR.TEMP.MAX}` (°C) | idem, para a temperatura |
| `{$PRISMA.XCVR.CONTROL:"<porta>"}` = 0 | silencia uma porta (uma faixa de QSFP é `"<porta> lane <n>"`) |

# PPPoE (desde a 0.155.3)

* plano de controle configurado e parado;
* plano de controle reiniciado sozinho;
* as sessões no ar caindo abaixo de `{$PRISMA.PPPOE.DROP.PCT}` (50%) do máximo da última hora, só acima de `{$PRISMA.PPPOE.MIN}` (10) sessões;
* servidor RADIUS marcado como fora;
* servidor RADIUS sem responder Access-Request por cinco minutos;
* pedidos de CoA ou Disconnect respondidos com nada.

# O shaper do PPPoE

O **shaper** é a parte que limita a velocidade de cada assinante ao plano contratado.

| Alarme | Nível |
|--------|-------|
| pacotes descartados por falta de buffers da caixa (`prBngShaperDroppedBoxBuffers`) acima de `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) por segundo durante cinco minutos | alto  |
| as filas ocupando mais de `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) dos buffers que podem ocupar durante cinco minutos | aviso |

O template também coleta o que aplica cada sentido, as sessões com shaper, as filas e os pacotes que passaram, esperaram e foram descartados por segundo.

# Ver também

* [Zabbix e o que o agente não serve](/s/wiki/doc/zabbix-e-o-que-o-agente-nao-serve-4iUgt9jGUN) — importar o template
* [O que vale colocar em gráfico](/s/wiki/doc/o-que-vale-colocar-em-grafico-9Ms8f2MbUb)
