# show hardware: ler a lista de placas

Esta página mostra como ler a lista de placas de rede do `show hardware`. Use numa caixa recém-instalada, para escolher qual placa entregar ao dataplane, ou quando o dataplane não tem interface nenhuma.


:::info
**Em poucas palavras:** cada placa vem com nome, endereço PCI, driver atual, enlace e velocidade. Embaixo vêm o MAC e o que acontece com o driver quando a placa for entregue ao dataplane. A primeira linha da tela diz quais placas o dataplane já tem, porque essas somem da lista do Linux.

:::

# Por que esta tela existe

`show interface` responde pelo **dataplane** (a parte da caixa que encaminha os pacotes). Numa caixa recém-instalada, o dataplane não recebeu placa nenhuma, então essa tela vem vazia, justamente no momento em que é preciso ver quais placas existem para escolher uma.

`show hardware` responde a outra pergunta: **quais placas físicas o Linux enxerga nesta caixa**, com o que basta para decidir.

# Exemplo

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
```

Acima da lista vem uma linha sobre o que o dataplane já tem. Abaixo dela, a contagem de placas e **o que a caixa vai fazer com cada uma** (ver [a rota padrão e as placas que o dataplane pega](/s/wiki/doc/show-hardware-a-rota-padrao-e-as-placas-que-o-dataplane-pega-PEhHwn7ZCU)).

# As colunas

| Coluna | O que é |
|--------|---------|
| `Interface` | O nome que o Linux dá à placa |
| `PCI`  | O endereço PCI, que é por onde o dataplane reclama o dispositivo |
| `Driver` | O driver que está com a placa **agora** |
| `Link` | O enlace, como o kernel o reporta |
| `Speed` | A velocidade, quando o kernel informa; `-` quando o enlace está caído e não há velocidade a informar |

**A coluna** `**Link**` **é larga** porque os valores que o kernel escreve ali não são só `up` e `down`. Quando o estado não pode ser lido, ele vira `unknown`, e existem `lowerlayerdown`, `notpresent`, `dormant` e `testing`. Em versões antigas a coluna tinha a largura exata de `up`, e num estado mais comprido o estado e a velocidade saíam colados (`unknown-`, `unknown1000Mb/s`).

# As linhas embaixo de cada placa

* O **MAC**, inteiro numa linha só: é o que se compara com a etiqueta da porta ou com a reserva no DHCP.
* O driver que está com a placa.
* O que acontece com esse driver quando a placa for entregue ao dataplane.

**Por que a última linha importa.** Toda caixa recém-instalada está com todas as placas em driver de kernel. Dizer só *"o DPDK não pega uma placa por esse driver"* é verdade, e se lê como *"esta placa não serve"*, ainda mais numa VM de uma placa só. Dizer **para qual driver a caixa move a placa** transforma um beco sem saída num passo.

O **DPDK** é o modo rápido em que o dataplane fala direto com a placa, sem passar pelo kernel. Para isso, a placa precisa estar num driver que o DPDK use.

# O veredito do driver

São três vereditos, e dois deles vêm com uma segunda linha que diz o que a caixa fará:

| Veredito | O que significa | Segunda linha |
|----------|-----------------|---------------|
| `<driver>, a kernel driver` | A placa está com o driver do kernel (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <driver de DPDK>` |
| `<driver> is a driver DPDK can use` | A placa já está preparada para o dataplane: `vfio-pci`, `uio_pci_generic` ou `igb_uio` | Nenhuma: não há nada a mover |
| `no driver is bound to it at all` | Nenhum driver está com o dispositivo | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <driver de DPDK>` |

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   vfio-pci         up             10000Mb/s
    b4:96:91:0d:1e:2f  vfio-pci is a driver DPDK can use
  ens1f1        0000:5e:00.1   (none)           down           -
    b4:96:91:0d:1e:30  no driver is bound to it at all
      DPDK needs a driver bound to the card; when this card is given to the
      dataplane the box moves it to vfio-pci
```

* **O nome do driver de DPDK é o desta caixa**, não um nome genérico. Numa caixa com IOMMU ligado ele sai `vfio-pci`; numa sem IOMMU, `uio_pci_generic`. A tela não recalcula essa escolha: ela pergunta a quem a faz de verdade na hora de entregar a placa, para que a tela não prometa um driver e a entrega use outro.
* `**(none)**` **na coluna** `**Driver**` é um estado normal, não um defeito. Acontece com a placa que já esteve com o dataplane e foi devolvida, e com a que o kernel não conseguiu reivindicar.
* **O** `**mlx5**` **da Mellanox é a exceção:** é um driver bifurcado, e o dataplane trabalha com ele sem trocar de driver.

# A primeira linha: o que o dataplane já tem

Ela vem sempre, antes da lista. Uma placa que o **dataplane já tomou** desaparece da listagem do Linux: ela não está mais lá para ser listada. Sem essa linha, uma placa entregue ao dataplane e uma placa que nunca existiu na caixa ficariam com a mesma cara, e uma dessas duas é defeito de hardware.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

Quando o dataplane não tem interface nenhuma, a linha é o **mesmo diagnóstico** que o `show interface` e o autoteste de boot dão, lido das mesmas fontes. Dois diagnósticos do mesmo fato que discordam entre si são piores que um.

## Quando a lista vem vazia

Uma caixa onde o Linux não enxerga placa PCI nenhuma recebe uma frase, não uma tabela vazia. A frase separa três casos, que têm a mesma cara numa tabela:

| Caso | O que a frase diz |
|------|-------------------|
| O dataplane já tem todas as placas | A linha de cima diz quais |
| O dataplane não pôde ser consultado | Onde esta caixa escreve por que o dataplane está calado: numa caixa instalada, `systemctl status prisma-routing-containers` e o log do contêiner do dataplane |
| Não há placa nenhuma em lugar nenhum | Que não há placa em lugar nenhum |

Uma placa virtio numa máquina virtual tem endereço PCI e serve: se ela não aparece aqui, também não está no Linux.

*"Não há nada a mostrar"* e *"não há nada errado"* têm a mesma aparência numa tela, e esta tela é lida numa caixa que não encaminha nada.

# Próximo passo

* [show hardware: a rota padrão e as placas que o dataplane pega](/s/wiki/doc/show-hardware-a-rota-padrao-e-as-placas-que-o-dataplane-pega-PEhHwn7ZCU)
