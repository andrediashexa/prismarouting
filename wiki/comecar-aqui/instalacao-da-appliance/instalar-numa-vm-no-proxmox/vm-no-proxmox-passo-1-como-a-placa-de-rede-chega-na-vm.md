# VM no Proxmox, passo 1: como a placa de rede chega na VM

A decisão que mais pesa no desempenho da VM: de que jeito a placa de rede de tráfego vai chegar até o Prisma. Há três jeitos.

# Os três jeitos

**Placa inteira (PCI passthrough).** O Proxmox entrega a placa física inteira para a VM, que passa a usá-la como se estivesse num servidor físico. É o mais rápido. Em troca, aquela placa fica só para essa VM.

**SR-IOV.** Algumas placas conseguem se dividir em várias "placas menores", chamadas **VFs** (funções virtuais). Cada VF é entregue a uma VM e funciona quase tão rápido quanto a placa inteira. Assim a mesma placa física atende o Prisma e outras VMs.

**Placa virtual (virtio).** A VM recebe uma placa de mentira, ligada a uma bridge do Proxmox. É o mais simples, mas cada pacote passa pelo switch virtual do host, e isso limita bastante quantos pacotes por segundo a VM consegue tratar.

# Comparando

|     | Placa inteira | SR-IOV | virtio |
|-----|---------------|--------|--------|
| Desempenho | igual a servidor físico | quase igual | bem menor |
| A placa fica só para a VM? | sim           | não, só a VF | não    |
| Precisa de placa especial? | não           | sim, com SR-IOV | não    |
| A VM migra a quente para outro host? | não           | não    | sim    |
| Bom para | produção      | produção | testes e gerência |


:::info
A **placa de gerência** (a que você usa para acessar a caixa) pode ser sempre virtio: ela não carrega o tráfego dos assinantes.

:::

# Próximo passo

[Passo 2: preparar o host](/s/wiki/doc/vm-no-proxmox-passo-2-preparar-o-host-IAIa5IJpSa)
