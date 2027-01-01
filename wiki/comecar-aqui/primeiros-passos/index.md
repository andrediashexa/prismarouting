# Primeiros passos

Esta página leva você da ISO até o prompt da caixa, em quatro etapas. A configuração do CGNAT, com a tela de cada passo, está na [página seguinte](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7).


:::info
**Em poucas palavras:** decida duas coisas, instale pela ISO com `install`, entre na VTY (a linha de comando da caixa) e siga para a configuração do CGNAT.

:::

# 1. Antes de começar, decida duas coisas

**Se alguma placa precisa ficar com o Linux.** O dataplane é a parte da caixa que encaminha os pacotes. Numa caixa com várias placas, ele fica com todas menos a que foi gravada como rede de gerência na instalação.

* Quer guardar outra placa (VLAN de gerência, caminho de backup, storage)? Use `interface <placa-dos-assinantes>` em `system` > `dataplane`. Isso faz a caixa reivindicar aquela placa e só aquela.
* Numa caixa de uma placa só não há o que decidir: ela vai para o dataplane e o endereço vai junto.

**Determinístico ou dinâmico.**

* **Tem endereço público para todos os assinantes ao mesmo tempo?** Use `mode deterministic`: zero log de alocação, a prova é a configuração.
* **Não tem?** Use `mode bpa`: sobreassinatura possível, um registro IPFIX (log de alocação) por bloco.

Conta rápida para o determinístico: `assinantes × block-size ÷ 64512` = quantos endereços públicos você precisa. 200 mil assinantes com blocos de 512 dão cerca de 1.588 endereços, um `/21`.

# 2. Instale

Dê boot pela ISO e digite `install`. Ele pergunta disco, hostname, fuso, tamanho do volume de log, rede de gerência e senha de root **antes** de escrever qualquer byte. O disco de boot nunca aparece na lista de alvos. Os detalhes, e a instalação não assistida, estão em [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

# 3. Entre na VTY

Console ou SSH caem direto na VTY:

```
prisma>
```

O prompt traz o nome da caixa. `prisma>` é o de uma caixa que ficou com o nome padrão da instalação, `prisma-routing`. Uma caixa instalada com outro hostname, ou renomeada com `hostname <nome>`, mostra `<nome>>` e, no modo de configuração, `<nome># [edit ...]`. As telas desta wiki usam `prisma>`.


:::info
**No primeiro boot o console fica quieto por um tempo, e isso é de propósito.** A caixa só oferece o login depois que o dataplane subiu. Veja por quê, e o que vale desde o primeiro comando, em [Primeiro contato com a VTY](/s/wiki/doc/primeiro-contato-com-a-vty-YtQods4hTS).

:::

# 4. Configure o CGNAT

Daqui em diante é a [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7): as placas, o endereço de cada porta, o pool, o `commit` e o `save`, cada um com a tela que a caixa mostra e como conferir antes de seguir.

Uma caixa recém-instalada já encaminha, e escolhe sozinha a placa do dataplane. Se ela tem mais de uma placa, ou você precisa guardar uma para o Linux, leia antes [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz).

## E o roteamento?

É configurado na mesma VTY, na mesma sessão e com o mesmo `commit`:

* rotas estáticas em `router static`;
* BGP em `router bgp`;
* política de roteamento em `policy-options`.

O mínimo para o CGNAT funcionar (a rota default e o anúncio do pool) está em [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7). O BGP completo, em [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).


:::warning
**Cuidado com MTU** (o maior pacote que a interface aceita). Uma interface sem `mtu`, e o par dela no Linux, começam em 1500, o padrão da caixa desde a 0.152.1 (numa placa que não chega a 1500, no máximo da placa). Um vizinho em outra MTU deixa a adjacência OSPF travada em Exchange, sem mensagem de erro. Ajuste com `mtu` dentro do bloco `interface`. Numa caixa instalada antes da 0.152.1 as interfaces seguem em 9000: a atualização escreveu `mtu 9000` nelas.

:::

# Como saber se deu certo

* O prompt da VTY aparece e o nome da caixa é o que você instalou.
* `show hardware` mostra as placas que o dataplane reivindicou, e a de gerência não está entre elas.
* Você sabe qual das duas decisões acima vale para o seu caso. O resto é a página seguinte.

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7): a configuração, com a tela de cada passo
* [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE): a conta rápida
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): as tarefas que vêm depois de estar no ar
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): cada campo do pool, campo a campo
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): quando algo não funcionar
