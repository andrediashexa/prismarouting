# Comandos de sistema: atualizar, reiniciar e desligar

Esta página reúne os comandos do modo operacional que mexem na máquina inteira: atualizar a versão, reiniciar o dataplane, reiniciar ou desligar a caixa, abrir um shell e instalar a partir da ISO.


:::info
**Em poucas palavras:** quase todos exigem `root` ou uma conta com `operator`. Os que interrompem o tráfego avisam o custo antes de agir. `system upgrade` sem versão só consulta, sem mudar nada.

:::

# Exemplo

```
prisma> system upgrade
```

Sem versão, a caixa diz qual versão roda e qual é a mais nova publicada. Com a versão (`system upgrade <versão>`), ela baixa o pacote, confere o `sha256` e atualiza.

# Os comandos

| Comando | O que faz | Quem pode |
|---------|-----------|-----------|
| `system upgrade [<versão>]` | sem versão, diz qual versão a caixa roda e qual é a mais nova publicada, sem mudar nada; com versão, baixa o pacote, recusa se o `sha256` não conferir e roda a atualização mostrando o que ela diz. A versão em uso e as anteriores são recusadas | só `root` ou uma conta com `operator`, como o `system reboot` |
| `system dataplane restart` | para e sobe o dataplane de novo. É o que leva para o DPDK uma placa adicionada com a caixa rodando. Diz o que custa antes de agir | só `root` ou uma conta com `operator`, como o `system reboot` |
| `system reboot` | reinicia a caixa (avisos abaixo) | só `root` ou uma conta com `operator` |
| `system shutdown` | desliga a caixa (avisos abaixo) | só `root` ou uma conta com `operator` |
| `start shell` | abre um shell como processo filho; `exit` volta para a VTY | só administradores: um shell nesta caixa é toda a capacidade de uma vez |
| `install` | instala o Prisma Routing num disco desta máquina. **Só existe rodando a partir da ISO** |           |


:::warning
`**system dataplane restart**` **para de encaminhar e descarta o bloco de portas de todo assinante.**

:::

# `system reboot` e `system shutdown`

**Quem pode:** só `root` ou uma conta com `operator` (o grupo `prisma-operator`, desde a 0.149.26). Ser `administrator` não basta: quem não tem `operator` é recusado antes de qualquer coisa acontecer.

Antes de agir, a caixa avisa o que custa:

* toda sessão nesta caixa termina;
* o dataplane para;
* **se há algo em vigor que o boot não repõe e não foi salvo, isso se perde no boot** (`save` o mantém). Contas, SSH e SNMP ficam na caixa e não contam; por isso uma appliance recém-instalada, sem nada salvo, não é avisada;
* **se há um** `**commit confirmed**` **sem confirmar, a caixa volta revertida** (`commit` confirma).

Os dois últimos avisos são medidos na hora e só aparecem quando são verdade.

| Comando | Depois |
|---------|--------|
| `system reboot` | a caixa volta sozinha assumindo a placa dela; nada precisa ser digitado no console dela |
| `system shutdown` | a caixa fica desligada até alguém ligá-la de novo, e só então volta assumindo a placa sozinha |

# Ver também

* [Comandos do modo operacional](/s/wiki/doc/comandos-do-modo-operacional-sUOGteknQT)
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA): o `save` e o `commit confirmed` citados nos avisos
