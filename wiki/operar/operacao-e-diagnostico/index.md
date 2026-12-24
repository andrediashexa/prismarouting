# Operação e diagnóstico

As regras que evitam incidente, a ordem em que a máquina sobe, e por onde começar quando alguém reclama. Para quem está com a caixa em produção.

O que esta página reunia está em três:

| Página | O que traz |
|--------|------------|
| [Regras que evitam incidente](/s/wiki/doc/regras-que-evitam-incidente-YxrR19JB5y) | as regras que evitam incidente |
| [Serviços e ordem de boot](/s/wiki/doc/servicos-e-ordem-de-boot-5587ObqYkN) | os serviços, a ordem de boot e o que cada um faz |

# Diagnóstico

```mermaid
flowchart TD
    P["Alguém reclamou"] --> Q{"Quantos afetados?"}
    Q -->|"um assinante"| S["show cgnat subscriber &lt;ip&gt;"]
    Q -->|"todos, de uma vez"| T["Mudança de mapeamento?<br/>show cgnat history"]
    Q -->|"um serviço específico"| A["FTP/RTSP/PPTP → ALG<br/>trava no meio → tcp-mss"]
    S --> S1{"resposta"}
    S1 -->|"not inside any configured pool"| E1["prefixo inside não cobre o IP"]
    S1 -->|"bloco cheio"| E2["max-blocks / block-size"]
    S1 -->|"normal"| E3["show cgnat drops"]
    E3 --> E4["'no pool for source address'<br/>ou uRPF barrando"]
```

## Por onde começar

| Pergunta | Comando |
|----------|---------|
| "esse assinante não navega" | `show cgnat subscriber <ip-interno>` |
| "está caindo pacote" | `show cgnat drops` |
| "de quem era esse IP:porta?" | `show cgnat translation <ip> <porta>` |
| "o pool vai encher?" | `show cgnat top` |
| "quantas sessões, por thread?" | `show cgnat session` |
| "o coletor está recebendo?" | `show cgnat logging`, e `show log kind collector` para quando ele sumiu e voltou |
| "o que aconteceu na caixa?" | `show log` |
| "quem fez commit, e de onde?" | `show log source vty` (ou `source api`) |
| "por que o dataplane reiniciou?" | `show log source dataplane`, e a linha `started by:` de `show system uptime` |
| "essa porta caiu? quando, e quantas vezes?" | `show log kind link` |
| "por que a sessão BGP caiu?" | `show log kind bgp` (o motivo do FRR) e `show log kind bfd` |
| "quem entrou na caixa, e quem errou a senha?" | `show log kind login` |
| "o pool esgotou?" | `show log kind pool` |
| "o que já estava errado quando a caixa subiu?" | `show log` — as linhas `standing at start:` da primeira leitura do boot |
| "quero ver os eventos chegando" | `monitor log` (os mesmos filtros; Ctrl-C para) |
| "os eventos estão chegando no meu syslog?" | `show system logging` — veja [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) |
| "quem mudou o pool, e quando?" | `show cgnat history` |
| "o que estou prestes a aplicar?" | `show configuration compare` |
| "que versão é essa máquina?" | `show version` |
| "quais daemons de roteamento estão de pé?" | `show version` |
| "a porta caiu ou alguém deu shutdown?" | `show interface terse` |
| "para que serve essa porta?" | `show interface description` |
| "o enlace está cheio?" | `show interface utilization <nome>` |
| "quanta luz chega nessa porta? o módulo está bem?" | `show interface <nome> transceiver` |
| "cabe mais sessão na memória do CGNAT?" | `show cgnat memory` |
| "quais ALGs estão valendo?" | `show cgnat alg` |
| "a trilha de configuração foi adulterada?" | `show cgnat history verify` |
| "quais placas a caixa tem, e qual ela tomou?" | `show hardware` |
| "quais núcleos fazem o quê?" | `show system cpu` |
| "o ajuste da caixa está bom? o que mudar?" | `show system tuning` e `show system tuning advice` |
| "o que da configuração salva ficou esperando uma placa?" | `show configuration pending` |
| "quanto cada núcleo está ocupado? tem steal?" | `show system cpu cores` |
| "como a memória está dividida?" | `show system memory` |
| "o agregado LACP está inteiro?" | `show lacp` |
| "a caixa alcança esse destino?" | `ping`, `traceroute` ou `mtr` |

## Sintomas conhecidos

| Sintoma | Causa provável |
|---------|----------------|
| Adjacência OSPF travada em Exchange | MTU herdada do TAP (o padrão da caixa, 1500; 9000 numa caixa instalada antes da 0.152.1). Ajuste com `mtu` dentro de `interface` |
| Um lado reclama de queda e a configuração está de pé | `show interface terse`: `Admin up` com `Link down` é cabo, transceiver ou o outro lado |
| `show interface` anota erros de CRC numa porta | fibra suja ou danificada, conector, ou um dos módulos: compare a potência de RX de `show interface <nome> transceiver` com a de TX do outro lado (abaixo) |
| `show interface` anota `rx power ... below its low warning` | pouca luz chegando: fibra, conector, um vão longo demais, ou o laser do outro lado |
| FTP/RTSP/PPTP conectam mas a transferência não começa | ALG correspondente desligado no pool |
| Conexões travam sem erro, em certos caminhos | MSS não rebaixado — configure `tcp-mss auto` |
| Assinante sem tradução e o pool não enche | prefixo dele coberto por um `bypass source` |
| Serviço não sobe no primeiro boot | ver `prisma-routing.service`; o self-test imprime a última mensagem dela |
| Autoteste diz `the records mirror is DEGRADED` | um dos dois discos de registros morreu; a caixa funciona, a guarda está por um fio |
| Tudo caiu ao mesmo tempo, sem alarme | mudança de mapeamento aplicada com `commit remap` |
| `show bgp` (ou `ospf`, ou `isis`) não responde | `show version` nomeia os daemons parados; um parado recebe configuração e não chega a lugar nenhum |
| A caixa subiu, roteia e não encaminha; `show interface` sem as placas | o dataplane desistiu de subir: leia `/var/log/prisma-routing/why-the-dataplane-stopped` |
| Sessão BGP caiu e voltou sem ninguém ver | `show log kind bgp`: cada queda com o motivo do FRR, e `went down and came back between two readings` quando caiu e voltou entre duas leituras |
| Porta que caiu e voltou rápido demais para alguém ver | `show log kind link`: `went down and came back between two readings (N time(s))` — o dataplane conta cada queda de link da porta, e o Linux, as das placas que ficaram com ele; a queda é registrada mesmo que as duas leituras tenham visto o link em pé |
| O módulo da placa de gerência (a que ficou com o Linux) | `show log kind transceiver`: módulo inserido, retirado, luz abaixo do aviso, com a placa nomeada `(held by Linux)` e origem `host`; uma placa virtio, que não tem módulo, não gera evento nenhum |
| A caixa subiu e parte da configuração não foi aplicada | uma placa que a configuração salva nomeia não estava lá no boot: o resto foi aplicado, e `show configuration pending` diz o que espera por ela. `save` é recusado enquanto houver pendência; quando a placa aparece, a caixa aplica o que faltava, e `clear configuration pending` desiste dela |
| A caixa ficou sem placas depois de um reinício | `show log kind gave-up`: o dataplane abandonado, ou o `system dataplane restart` que não terminou, e por quê |
| Os assinantes PPPoE caíram todos juntos | `show log kind exit`: o plano de controle PPPoE parou, e por quê (o código, o sinal, um commit); `show log kind start` diz quem o pôs de pé de novo |
| `show system uptime` diz `restarted after the boot` | `show log source dataplane` diz a causa: um `system dataplane restart` (de quem), uma atualização, ou `unexpected` — ninguém pediu, e `why-the-dataplane-stopped` costuma ter o motivo |
| Sessões novas recusadas com a caixa de pé | `show cgnat memory`: a memória do CGNAT encheu, e a caixa recusa em vez de cair. `memory` em `nat` > `cgnat` dá mais, a partir do próximo boot |
| Assinante não alcança a própria caixa (gateway, DNS, SSH) | versões anteriores à 0.136.1 traduziam o tráfego para os endereços da caixa; atualize |

## Erros de CRC numa porta óptica

Erro de CRC é quadro que chegou corrompido. Numa porta óptica, quase sempre é a camada física: fibra suja, dobrada ou danificada, conector mal encaixado, ou um módulo no fim da vida — deste lado ou do outro. Foi assim que este diagnóstico nasceu: uma porta do X520 contando 0,58% dos quadros com erro de CRC, e ninguém conseguia ler a potência óptica do lado da caixa para comparar com a do switch.


1. `show interface` mostra a nota quando a taxa passa de 0,01% desde que os contadores começaram.
2. `show interface <nome> transceiver` dá a potência de RX **deste** lado, e a de TX. No switch do outro lado, `display transceiver interface <porta> verbose` (Huawei) ou `show interfaces diagnostics optics <porta>` (Junos) dá as dele.
3. Compare: a RX de um lado deve ser a TX do outro menos a perda do enlace (fibra e conectores, alguns dB num enlace curto). RX muito abaixo da TX do outro lado é perda no caminho — limpe e reencaixe os conectores, troque o cordão. RX normal dos dois lados com CRC continuando aponta para um dos módulos.
4. O estado de cada linha diz se o próprio módulo considera o valor fora: `low warn` antes de `low alarm`.

A leitura não para o encaminhamento: não é preciso devolver a placa ao Linux para usar o `ethtool -m`, que era o único caminho antes da 0.151.15 e derrubava o dataplane. O mesmo valor vai pelo SNMP (`prTransceiver`, com itens e gatilhos no template do Zabbix) e pela API (`ListTransceivers`).

## Duas armadilhas de diagnóstico

**A CLI de texto do dataplane sai com código 0 mesmo quando falha.** É por isso que a VTY não fala com o dataplane por texto: ela usa a API binária, que responde se deu certo. Nada nesta wiki pede para você descer até lá, e o código de retorno que você veria ali não é prova de nada.

**Um contador não é evidência.** Um ALG incrementa o contador dele tendo a reescrita saído certa ou não. Confira o pacote, não o contador.

# Ausências conhecidas

Não reporte como falha — são decisões registradas:

* **Sincronismo de sessão no failover** — recusado por custo. O par ativo/standby existe e preserva endereço público e bloco de portas; conexões em curso caem, como em qualquer NAT.
* **Números de throughput** — bits por segundo não foram medidos em placa que o DPDK controle nativamente. O que **foi** medido é quanto um pacote custa aos nós de tradução, em ciclos de CPU. Qualquer figura em bit/s é não verificada.
* **Log por fluxo** — recusado por projeto.
* **Migração graciosa de pool** — daria dois mapeamentos para um assinante, e a aritmética reversa não saberia distingui-los, abrindo mão exatamente da propriedade que o modo determinístico existe para fornecer.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a referência de cada comando de diagnóstico
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — os mesmos números na NMS
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — a correção, depois do diagnóstico
