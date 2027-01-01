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

# Como estes objetos se comportam

* O tuning, o self-test e os commits continuam respondendo **com o dataplane parado**: é justamente a caixa cujo dataplane não subiu que precisa deles.
* Os contadores recomeçam a cada boot.
* Um grupo que a caixa ainda não tem (o self-test não rodou, nenhuma configuração aplicada desde o boot) simplesmente não aparece, em vez de aparecer zerado.

# Próximo passo

[Os módulos ópticos: prTransceiver](/s/wiki/doc/os-modulos-opticos-prtransceiver-JXxBF0gmg1)
