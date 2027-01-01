# Rodar o Prisma Routing numa máquina virtual

Esta página diz o que uma máquina virtual precisa ter para a caixa encaminhar, e o que muda nela em relação a um servidor físico. É para quem vai avaliar o produto num hipervisor, ou pô-lo em produção num.


:::info
**Quer o passo a passo?** O guia [Instalar numa VM no Proxmox](/s/wiki/doc/instalar-numa-vm-no-proxmox-f4UamIfngJ) leva da criação da VM ao desempenho máximo, em oito passos curtos. Esta página e as filhas explicam o que a caixa ajusta sozinha numa VM.

:::


:::info
**Em poucas palavras:** dê à VM pelo menos 6 GB de RAM (8 GB recomendado) e um processador com SSE4.2. Avalie só depois do segundo boot. Use placas virtio com várias filas, e meça vazão de produção numa placa física, não na VM.

:::

# O essencial

| Recurso | O que pedir | Por quê |
|---------|-------------|---------|
| RAM     | **6 GB no mínimo, 8 GB recomendado** | Com 4 GB a caixa sobe, mas não encaminha |
| Processador | **SSE4.2** (AVX2 é aproveitado quando existe) | Sem SSE4.2 o dataplane morre na partida. O modelo genérico `qemu64` não tem |
| Placa de rede | **virtio**  | É o caso comum e o mais testado |
| Boots   | **avalie a partir do segundo** | O ajuste de memória e de núcleos só vale a partir do boot seguinte à instalação |

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [VM: memória e processador](/s/wiki/doc/vm-memoria-e-processador-GPMwWW0Hl9) | Quanto de RAM, qual modelo de processador, e o que a caixa faz sem páginas de 1 GB |
| [VM: placas de rede virtuais](/s/wiki/doc/vm-placas-de-rede-virtuais-2YlKcsEaVa) | Virtio, VM sem IOMMU, placa física passada à VM e placa acrescentada com a VM ligada |
| [VM: MTU e filas da placa virtual](/s/wiki/doc/vm-mtu-e-filas-da-placa-virtual-oKkWxDpA25) | Com que MTU as interfaces começam e por que as filas limitam os workers |
| [VM: desligar e o agente do QEMU](/s/wiki/doc/vm-desligar-e-o-agente-do-qemu-qW71fraiKB) | Como desligar sem perder registros de retenção |
| [VM: a afinação que a caixa sugere](/s/wiki/doc/vm-a-afinacao-que-a-caixa-sugere-VfsTPU8fIC) | O que `show system tuning advice` mede e recomenda |
| [VM: fixar vCPUs e memória no hospedeiro](/s/wiki/doc/vm-fixar-vcpus-e-memoria-no-hospedeiro-bh5oxgtvO8) | Como gerar a afinação do hipervisor a partir da topologia do host |
| [VM: o que uma medição de vazão mede](/s/wiki/doc/vm-o-que-uma-medicao-de-vazao-mede-Z9fISiPvFJ) | Por que um número de vazão numa VM não é o da caixa |

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): quanto de máquina e de endereços o seu caso exige
* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5): a instalação em disco, passo a passo
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ): `mtu`, endereços e o bloco `interface`
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): o autoteste de boot e o que ele diz
* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R): a placa de gerência (numa VM, em geral virtio) numa VRF própria, com o gateway dela
