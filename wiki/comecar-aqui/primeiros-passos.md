# Primeiros passos

Da ISO ao primeiro assinante traduzido, em quatro etapas. Esta página leva você até o prompt da caixa; a configuração do CGNAT, com a tela de cada passo, é a [página seguinte](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7).

```mermaid
flowchart LR
    A["1. Decidir<br/>determinístico ou dinâmico"] --> B["2. Instalar pela ISO"]
    B --> C["3. Entrar na VTY"]
    C --> D["4. Configurar o CGNAT<br/>passo a passo"]
```

## 1. Antes de começar, decida duas coisas

**1. Se alguma placa precisa ficar com o Linux.** Numa caixa com várias placas, o dataplane fica com todas menos a que foi gravada como rede de gerência na instalação. Se você quer guardar outra — VLAN de gerência, caminho de backup, storage —, é `interface <placa-dos-assinantes>` em `system` > `dataplane`, que faz a caixa reivindicar aquela e só aquela. Numa caixa de uma placa só não há o que decidir: ela vai para o dataplane e o endereço vai junto.

**2. Determinístico ou dinâmico.**

```mermaid
flowchart TD
    Q{"Tem endereço público para<br/>TODOS os assinantes ao mesmo tempo?"}
    Q -->|Sim| DET["mode deterministic<br/>zero log de alocação<br/>a prova é a configuração"]
    Q -->|Não| DIN["mode bpa<br/>sobreassinatura possível<br/>um registro IPFIX por bloco"]
```

Conta rápida para o determinístico: `assinantes × block-size ÷ 64512` = quantos endereços públicos você precisa. 200 mil assinantes com blocos de 512 dão cerca de 1.588 endereços — um `/21`.


## 2. Instalar

Dê boot pela ISO e digite `install`. Ele pergunta disco, hostname, fuso, tamanho do volume de log, rede de gerência e senha de root **antes** de escrever qualquer byte, e o disco de boot nunca aparece na lista de alvos. Os detalhes, e a instalação não assistida, estão em [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

## 3. Entrar

Console ou SSH caem direto na VTY:

```
prisma>
```

O prompt traz o nome da caixa: `prisma>` é o de uma caixa que ficou com o nome padrão da instalação, `prisma-routing`. Uma caixa instalada com outro hostname, ou renomeada com `hostname <nome>`, mostra `<nome>>` e, no modo de configuração, `<nome># [edit ...]`. As telas desta wiki usam `prisma>`.

Três coisas que valem desde o primeiro comando:

| O quê | Como funciona |
|-------|---------------|
| Saída longa | todo `show` maior que a tela para em `--More--`: espaço mostra a próxima tela, Enter a próxima linha, `q` ou Ctrl-C param a saída e não a sessão. `\| no-more` no fim do comando mostra tudo de uma vez |
| Ctrl-C | apaga a linha que está sendo digitada, ou interrompe o comando em curso, e volta ao prompt. Não encerra a sessão. Durante `commit`, `rollback` e o carregamento de uma configuração ele é ignorado |
| Shell | `start shell` abre um shell no sistema, e `exit` volta para a VTY. Só para `root` e contas `prisma-admin` — ver [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) |

A VTY roda num container próprio, o plano de gerência, com a sua conta e o seu papel. Isso não muda nada do que você digita; está explicado na página de acesso.


:::info
**No primeiro boot o console fica quieto por um tempo, e isso é de propósito.** A caixa só oferece o prompt de login depois que o dataplane subiu. Se o VPP demora, o prompt demora junto — a caixa não travou, está esperando.

O motivo é prático: uma VTY aberta antes do dataplane responder não consegue ler a configuração da caixa, e o `configure` digitado ali montaria um candidato incompleto. Enquanto isso, o self-test escreve o relatório de boot no mesmo console; o prompt aparece depois dele, inteiro.

Se mesmo assim você entrar num momento em que o dataplane ainda não respondeu, o `configure` recusa e diz isso, em vez de deixar você trabalhar em cima de uma leitura vazia.

:::


## 4. Configurar o CGNAT

Daqui em diante é a [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7): as placas, o endereço de cada porta, o pool, o `commit` e o `save`, cada um com a tela que a caixa mostra e como conferir antes de seguir.

Uma caixa recém-instalada já encaminha, e escolhe sozinha a placa do dataplane. Se ela tem mais de uma placa, ou você precisa guardar uma para o Linux, leia antes [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz).

## E o roteamento?

É configurado na mesma VTY, na mesma sessão e com o mesmo `commit`: rotas estáticas em `router static`, BGP em `router bgp`, e política de roteamento em `policy-options`. O mínimo para o CGNAT funcionar — a rota default e o anúncio do pool — está em [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7); o BGP completo, em [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).


:::warning
**Cuidado com MTU.** Uma interface sem `mtu`, e o par dela no Linux, começam em 1500, o padrão da caixa desde a 0.152.1 (numa placa que não chega a 1500, no máximo da placa). Um vizinho em outra MTU deixa a adjacência OSPF travada em Exchange, sem mensagem de erro. Ajuste com `mtu` dentro do bloco `interface`. Numa caixa instalada antes da 0.152.1 as interfaces seguem em 9000: a atualização escreveu `mtu 9000` nelas.

:::


# Como conferir

* O prompt da VTY aparece e o nome da caixa é o que você instalou.
* `show hardware` mostra as placas que o dataplane reivindicou, e a de gerência não está entre elas.
* Você sabe qual das duas decisões acima vale para o seu caso: o resto é a página seguinte.

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — a configuração, com a tela de cada passo
* [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE) — a conta rápida

* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — as tarefas que vêm depois de estar no ar
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — cada campo do pool, campo a campo
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — quando algo não funcionar
