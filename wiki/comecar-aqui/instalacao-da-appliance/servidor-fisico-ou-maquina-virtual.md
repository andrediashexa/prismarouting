# Servidor físico ou máquina virtual?

O Prisma Routing roda tanto direto num servidor (o chamado *bare metal*) quanto dentro de uma máquina virtual. Esta página ajuda a escolher antes de começar.


:::info
**Em poucas palavras:** para produção com muito tráfego, prefira servidor físico. Para testar, avaliar ou aproveitar um servidor que já roda Proxmox, uma VM bem configurada atende.

:::

# A diferença, sem rodeios

Um roteador passa o dia recebendo pacotes da placa de rede e mandando de volta. Quanto menos coisa existir entre o processador e a placa, mais rápido ele trabalha.

* **No servidor físico**, o Prisma fala direto com a placa. Não há ninguém no meio.
* **Numa VM**, existe o hipervisor no meio: ele divide o processador com outras VMs e, dependendo de como a placa chega até a VM, os pacotes passam por um switch virtual antes.

Uma VM bem configurada chega muito perto do servidor físico. Uma VM com a configuração padrão fica bem atrás.

# Qual escolher

| Situação | Recomendação |
|----------|--------------|
| Produção, muitos assinantes, tráfego alto | **Servidor físico** |
| Produção num servidor que já roda Proxmox, com placa dedicada ou SR-IOV | **VM**, seguindo todos os passos do guia |
| Laboratório, avaliação, aprender o produto | **VM**, pode ser com placa virtual comum |

# Próximo passo

* Vai de servidor físico? Siga [Instalar num servidor físico](/s/wiki/doc/instalar-num-servidor-fisico-hruYN1ZI6p).
* Vai de VM? Siga [Instalar numa VM no Proxmox](/s/wiki/doc/instalar-numa-vm-no-proxmox-f4UamIfngJ).
