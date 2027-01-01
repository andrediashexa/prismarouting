# O estado da caixa: tuning, self-test, commits e trilha

Esta página descreve os objetos da MIB do Prisma que dizem se a caixa subiu como planejado, se o autoteste passou, se a configuração em uso está salva e se a trilha de configuração está íntegra.


:::info
**Em poucas palavras:** desde a 0.147.1. Estes objetos respondem mesmo com o dataplane parado. Guarde `prAuditHeadDigest` na NMS: é o que mostra se a trilha foi reescrita.

:::

# Tuning e self-test

O **tuning** é o ajuste que a caixa faz no kernel (núcleos isolados, hugepages) para o dataplane. **Hugepages** são páginas grandes de memória: o processador trabalha menos para encontrar cada pacote.

| Objeto | O que traz |
|--------|------------|
| `prTuningState` | `tuned` (o kernel tem o que o tuner pediu), `betweenPlans` (a caixa roda com menos workers que o planejado até o próximo reboot) ou `firstBoot` (configuração conservadora até o reboot) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers agora e no próximo boot |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPUs isoladas agora e as que o tuner pediu |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reservadas agora e as pedidas. Menos que o pedido é memória do dataplane menor que a planejada |
| `prSelfTestVerdict` | o veredito do self-test do boot: `ready`, `readyWithWarnings`, `notForwarding` (saudável, mas sem interface para encaminhar) ou `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | falhas, avisos e quando rodou |

# Commits

| Objeto | O que traz |
|--------|------------|
| `prConfigCommits` | configurações aplicadas desde o boot (commits, o carregamento do boot, rollbacks, reversões) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | quando e quem aplicou a última: `boot` para o carregamento do boot, `confirm-expired` para uma reversão |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | um `commit confirmed` esperando confirmação, e quando a caixa reverte se ninguém confirmar |
| `prConfigConfirmReverts` | `commit confirmed` que ninguém confirmou e a caixa reverteu. Quase sempre é uma mudança que derrubou a sessão de quem a fez |
| `prConfigRollbacks` | rollbacks para uma revisão anterior |
| `prConfigSavedDiffers` | a configuração em uso não está salva: um reboot voltaria sem as mudanças. Falta um `save` |

# A trilha de configuração

| Objeto | O que traz |
|--------|------------|
| `prAuditState` | `intact`, `empty`, `broken` (entrada alterada ou removida do meio), `truncated` (removidas do fim) ou `incomplete` (escritas que falharam) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | as entradas, a última e seu SHA-256, e as perdidas |


:::warning
**Guarde o digest na NMS.** Uma trilha reescrita do zero ainda confere, e só a cabeça (`prAuditHeadDigest`) guardada fora da caixa mostra a diferença.

:::

# Pacotes por segundo de cada porta: prInterface

O que enche uma placa ou um worker são **pacotes**, não bits. A tabela `prInterfaceTable` traz uma linha por interface, com o mesmo índice (`ifIndex`) da IF-MIB. Existe desde a 0.165.0.

| Objeto | O que traz |
|--------|------------|
| `prInterfaceName` | o nome da interface |
| `prInterfacePacketsIn`, `prInterfacePacketsOut` | pacotes recebidos e enviados, de todos os tipos, como contador |
| `prInterfacePpsIn`, `prInterfacePpsOut` | pacotes por segundo, já calculados |

* **Na NMS, use os contadores** e deixe ela calcular a taxa. O template de Zabbix já faz assim.
* Os valores `Pps` são a média desde a leitura anterior do agente (dez segundos ou mais). Servem para um `snmpget` na mão. Na primeira leitura eles não aparecem, e isso não quer dizer zero.
* O que a placa descartou antes do dataplane não está aqui: está em `ifInDiscards`.

# O link entre os processadores (QPI/UPI): prProcessorLink

Numa caixa com dois processadores, uma placa ligada a um deles e um worker ou memória no outro fazem cada pacote atravessar o link entre os dois. Existe desde a 0.165.0.

| Objeto | O que traz |
|--------|------------|
| `prProcessorLinkSent`, `prProcessorLinkReceived` | bytes que cada processador enviou ao outro e recebeu dele. O índice é o número do processador mais um |

* A tabela fica **vazia** com um processador só, numa máquina virtual, ou num modelo cujos contadores a caixa não conhece. Vazia não quer dizer sem tráfego.
* A velocidade máxima do link não é informada: a caixa não a conhece.
* Nos Xeon Scalable (UPI) a leitura segue a documentação da Intel e ainda não foi comparada com uma carga conhecida.

# Como estes objetos se comportam

* O tuning, o self-test e os commits continuam respondendo **com o dataplane parado**: é justamente a caixa cujo dataplane não subiu que precisa deles.
* Os contadores recomeçam a cada boot.
* Um grupo que a caixa ainda não tem (o self-test não rodou, nenhuma configuração aplicada desde o boot) simplesmente não aparece, em vez de aparecer zerado.

# Próximo passo

[Os módulos ópticos: prTransceiver](/s/wiki/doc/os-modulos-opticos-prtransceiver-JXxBF0gmg1)
