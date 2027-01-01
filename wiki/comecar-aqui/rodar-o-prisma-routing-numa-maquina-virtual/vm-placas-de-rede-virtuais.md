# VM: placas de rede virtuais

Esta página explica como a caixa trata cada tipo de placa de rede numa VM: virtio, placa física passada pelo hipervisor e placa acrescentada com a VM ligada.

# Que placa a caixa aceita

| Situação | O que a caixa faz |
|----------|-------------------|
| Placa **virtio** | É o caso comum e o mais testado. Entregue ao dataplane como qualquer placa PCI |
| Placa **virtio legada** (a que o QEMU dá a uma VM sem IOMMU) | Também é entregue, desde a versão 0.121. Antes disso o dataplane subia e não pegava a porta, sem dizer por quê |
| Interface **sem endereço PCI** (bridge, bond, veth, `lo`) | Não pode ser entregue ao dataplane. A caixa sobe, roteia e não encaminha, e o autoteste de boot diz isso |

# VM sem IOMMU

A **IOMMU** é a peça que limita a memória que uma placa pode acessar, como um porteiro entre a placa e a RAM. A maioria das VMs não tem IOMMU virtual. A caixa percebe isso no boot e liga a placa ao dataplane pelo driver `uio_pci_generic` em vez de `vfio-pci`.

|     | Com IOMMU | Sem IOMMU |
|-----|-----------|-----------|
| Driver usado | `vfio-pci` | `uio_pci_generic` |
| O que você ganha ou perde | A placa só alcança a memória que recebeu, então um defeito no dataplane não escreve fora dela | Encaminha igual, sem essa proteção |
| Onde conferir | `show hardware` diz, por placa ainda não entregue, para qual driver a caixa vai movê-la | O mesmo   |

# Placa física passada para a VM

Uma placa física entregue à VM pelo hipervisor (*PCI passthrough*) é tratada como qualquer placa PCI da caixa. O dataplane a reivindica pela mesma regra e com o nome que o Linux deu a ela.

* Numa VM sem IOMMU virtual, ela vai para o `uio_pci_generic`, como uma placa virtio. Até a 0.141.0 uma placa física nesse driver não chegava ao dataplane, que subia sem ela. Desde a 0.141.1 ela encaminha.
* O `uio_pci_generic` precisa de uma interrupção INTx legada. Uma placa que só tem MSI-X é recusada por ele, e a caixa diz isso no boot. O que torna o `vfio-pci` disponível é ligar uma IOMMU para a VM.

Nessa placa vale tudo o que [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) diz sobre placas físicas. É nela que uma medição de vazão significa alguma coisa.

# Placa acrescentada com a VM ligada

Uma placa posta na VM pelo hipervisor com a caixa rodando encaminha **na hora**, sem reiniciar nada:

| Etapa | O que acontece |
|-------|----------------|
| A placa aparece | A caixa só a pega se a regra do boot também pegaria. Uma placa com endereço IPv4 ou com a rota padrão fica com o Linux |
| A caixa a pega | Ela entra no dataplane pelo **AF_XDP**, com o nome que o Linux deu e o MAC da própria placa |
| Você configura | Como qualquer outra: `interface <nome>`, endereço, `no shutdown`, `commit` |
| `show interface` | Avisa, abaixo da contagem, que ela foi acrescentada com a caixa rodando e encaminha por AF_XDP até o dataplane reiniciar |
| `system dataplane restart` | Passa a placa para o modo definitivo (DPDK), na janela que você escolher. Um reboot faz o mesmo |

O **AF_XDP** é um caminho em que a placa continua lida pelo driver do kernel. Ele custa velocidade, não correção. Numa placa virtio de uma fila só, o próprio kernel avisa que o envio fica num modo mais lento.


:::warning
`system dataplane restart` para o encaminhamento até o dataplane voltar e **descarta o bloco de portas e as sessões de todos os assinantes**. O dataplane volta com a configuração **salva**: o que foi aplicado com `commit` e não foi salvo não volta. A tela diz o custo antes de agir. Medido numa VM: 18 segundos sem encaminhar.

:::

# Próximo passo

[VM: MTU e filas da placa virtual](/s/wiki/doc/vm-mtu-e-filas-da-placa-virtual-oKkWxDpA25)
