# Diagnóstico: sintomas conhecidos

Esta página lista sintomas que já apareceram em produção, com a causa provável e o que fazer. Procure o seu sintoma no grupo certo.

# Enlace e camada física

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| um lado reclama de queda e a configuração está de pé | cabo, transceiver ou o outro lado | `show interface terse`: `Admin up` com `Link down` confirma |
| `show interface` anota erros de CRC numa porta | fibra suja ou danificada, conector, ou um dos módulos | compare a potência de RX de `show interface <nome> transceiver` com a de TX do outro lado; veja [erros de CRC](/s/wiki/doc/diagnostico-erros-de-crc-numa-porta-optica-HFzRgVAhwc) |
| `show interface` anota `rx power ... below its low warning` | pouca luz chegando: fibra, conector, um vão longo demais, ou o laser do outro lado | veja [erros de CRC](/s/wiki/doc/diagnostico-erros-de-crc-numa-porta-optica-HFzRgVAhwc) |
| porta que caiu e voltou rápido demais para alguém ver | —              | `show log kind link`: `went down and came back between two readings (N time(s))`. O dataplane conta cada queda de link da porta, e o Linux, as das placas que ficaram com ele; a queda é registrada mesmo que as duas leituras tenham visto o link em pé |
| o módulo da placa de gerência (a que ficou com o Linux) | —              | `show log kind transceiver`: módulo inserido, retirado, luz abaixo do aviso, com a placa nomeada `(held by Linux)` e origem `host`. Uma placa virtio, que não tem módulo, não gera evento nenhum |

# CGNAT e assinantes

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| FTP/RTSP/PPTP conectam, mas a transferência não começa | ALG correspondente desligado no pool | religue o ALG no pool |
| conexões travam sem erro, em certos caminhos | MSS não rebaixado | configure `tcp-mss auto` |
| assinante sem tradução, e o pool não enche | o prefixo dele está coberto por um `bypass source` | confira as listas de bypass |
| tudo caiu ao mesmo tempo, sem alarme | mudança de mapeamento aplicada com `commit remap` | confira `show cgnat history` |
| sessões novas recusadas com a caixa de pé | a memória do CGNAT encheu, e a caixa recusa em vez de cair | `show cgnat memory`. `memory` em `nat` > `cgnat` dá mais, a partir do próximo boot |
| assinante não alcança a própria caixa (gateway, DNS, SSH) | versões anteriores à 0.136.1 traduziam o tráfego para os endereços da caixa | atualize    |
| os assinantes PPPoE caíram todos juntos | o plano de controle PPPoE parou | `show log kind exit` diz por quê (o código, o sinal, um commit); `show log kind start` diz quem o pôs de pé de novo |

# Roteamento

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| adjacência OSPF travada em Exchange | MTU herdada do TAP (o padrão da caixa, 1500; 9000 numa caixa instalada antes da 0.152.1) | ajuste com `mtu` dentro de `interface` |
| `show bgp` (ou `ospf`, ou `isis`) não responde | um daemon parado recebe configuração e não chega a lugar nenhum | `show version` nomeia os daemons parados |
| sessão BGP caiu e voltou sem ninguém ver | —              | `show log kind bgp`: cada queda com o motivo do FRR, e `went down and came back between two readings` quando caiu e voltou entre duas leituras |

# Boot e dataplane

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| serviço não sobe no primeiro boot | falha em `prisma-routing.service` | veja `prisma-routing.service`; o autoteste imprime a última mensagem dela |
| autoteste diz `the records mirror is DEGRADED` | um dos dois discos de registros morreu | a caixa funciona, mas a guarda está por um fio |
| a caixa subiu, roteia e não encaminha; `show interface` sem as placas | o dataplane desistiu de subir | leia `/var/log/prisma-routing/why-the-dataplane-stopped`; veja [A caixa subiu e não encaminha](/s/wiki/doc/a-caixa-subiu-e-nao-encaminha-MJT8B3E4jW) |
| a caixa subiu e parte da configuração não foi aplicada | uma placa que a configuração salva nomeia não estava lá no boot; o resto foi aplicado | `show configuration pending` diz o que espera por ela. `save` é recusado enquanto houver pendência; quando a placa aparece, a caixa aplica o que faltava, e `clear configuration pending` desiste dela |
| a caixa ficou sem placas depois de um reinício | o dataplane abandonado, ou o `system dataplane restart` que não terminou | `show log kind gave-up` diz qual e por quê |
| `show system uptime` diz `restarted after the boot` | um `system dataplane restart` (de quem), uma atualização, ou `unexpected` (ninguém pediu) | `show log source dataplane` diz a causa; no caso `unexpected`, `why-the-dataplane-stopped` costuma ter o motivo |

# Duas armadilhas de diagnóstico

* **A CLI de texto do dataplane sai com código 0 mesmo quando falha.** É por isso que a VTY não fala com o dataplane por texto: ela usa a API binária, que responde se deu certo. Nada nesta wiki pede para você descer até lá, e o código de retorno que você veria ali não é prova de nada.
* **Um contador não é evidência.** Um ALG incrementa o contador dele tendo a reescrita saído certa ou não. Confira o pacote, não o contador.

# Ver também

* [Diagnóstico: que comando responde a cada pergunta](/s/wiki/doc/diagnostico-que-comando-responde-a-cada-pergunta-QhhOzSfS7h)
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt)
