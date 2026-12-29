# Instalar numa VM no Proxmox

O roteiro para rodar o Prisma Routing numa máquina virtual do Proxmox VE com o melhor desempenho possível. São oito passos curtos; faça na ordem.


:::info
**Por que tantos passos?** Com a configuração padrão do Proxmox, uma VM de roteador rende bem menos do que poderia. Cada passo tira um obstáculo do caminho dos pacotes. Se a VM é só para testar, os passos 1, 4, 6 e 8 bastam.

:::

| Passo | Página | O que você faz |
|-------|--------|----------------|
| 1     | [Como a placa de rede chega na VM](/s/wiki/doc/vm-no-proxmox-passo-1-como-a-placa-de-rede-chega-na-vm-i6fcreMnvg) | escolhe entre placa inteira, SR-IOV ou placa virtual |
| 2     | [Preparar o host](/s/wiki/doc/vm-no-proxmox-passo-2-preparar-o-host-IAIa5IJpSa) | liga a IOMMU e reserva memória no Proxmox |
| 3     | [Criar as VFs de SR-IOV](/s/wiki/doc/vm-no-proxmox-passo-3-criar-as-vfs-de-sr-iov-ClLFU2AUKI) | só se escolheu SR-IOV no passo 1 |
| 4     | [Criar a VM](/s/wiki/doc/vm-no-proxmox-passo-4-criar-a-vm-5XHvGaI2C3) | processador, memória e disco do jeito certo |
| 5     | [Entregar a placa à VM](/s/wiki/doc/vm-no-proxmox-passo-5-entregar-a-placa-a-vm-p0U3xkKgbC) | liga a placa de tráfego na VM |
| 6     | [Instalar o Prisma na VM](/s/wiki/doc/vm-no-proxmox-passo-6-instalar-o-prisma-na-vm-TAsCXsK37P) | instala e reinicia duas vezes |
| 7     | [Fixar os núcleos](/s/wiki/doc/vm-no-proxmox-passo-7-fixar-os-nucleos-FXTFT1OWu9) | prende cada vCPU num núcleo do host |
| 8     | [Conferir e erros comuns](/s/wiki/doc/vm-no-proxmox-passo-8-conferir-e-erros-comuns-pQ5Xa0Azmy) | confere tudo e resolve o que faltou |

Os comandos são do Proxmox VE 8, rodados no shell do host. Nos exemplos, `<vmid>` é o número da VM, `enp94s0f0` é o nome de uma porta e `0000:5e:00.0` é o endereço PCI de uma placa: troque pelos do seu servidor.

O que a caixa já ajusta sozinha dentro de uma VM está em [Rodar o Prisma Routing numa máquina virtual](/s/wiki/doc/rodar-o-prisma-routing-numa-maquina-virtual-4l9Vu3QoL5).
