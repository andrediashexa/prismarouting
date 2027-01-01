# IOMMU: com ou sem, e o que muda

Esta página explica que driver a placa recebe com e sem IOMMU, e como ler a mensagem quando a entrega da placa ao dataplane falha.

A **IOMMU** é a peça do processador que limita a memória que cada placa pode acessar, como um porteiro entre a placa e a RAM.


:::info
**Em poucas palavras:** com IOMMU a placa vai para o `vfio-pci`, protegido. Sem IOMMU vai para o `uio_pci_generic`, que encaminha igual mas sem essa proteção. Ligue a IOMMU no firmware se a máquina tiver.

:::

# Com ou sem IOMMU

|     | Com IOMMU no firmware | Sem IOMMU |
|-----|-----------------------|-----------|
| Driver | `vfio-pci`            | `uio_pci_generic` |
| Proteção | Um defeito no dataplane não consegue escrever em memória que o dispositivo nunca recebeu | **Nenhuma** dessas |
| Por quê | O `vfio-pci` passa o dispositivo pela IOMMU | Sem IOMMU o `vfio-pci` carrega e recusa todo dispositivo |

Sem IOMMU, a caixa **diz na tela** que driver está usando:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

A escolha é feita onde dá para explicá-la, e não descoberta como um bind (a ligação da placa ao driver) que falha sem motivo aparente.

Ligue a IOMMU no firmware (`VT-d` na Intel, `AMD-Vi` na AMD) se a máquina tiver. É uma opção de firmware, não um ajuste do produto.

# Quando a entrega da placa falha

Se a placa não aceitar o driver, a caixa diz em que estado ela ficou. O estado pior de todos, placa sem driver nenhum, é dito por extenso:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Depois vem o conselho, e ele é **o da sua caixa**.

**Numa caixa com IOMMU:**

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

**Numa caixa sem IOMMU:**

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```


:::info
Por um tempo as duas caixas recebiam a mesma frase, mandando conferir `intel_iommu=on` na linha de comando do kernel. Ela estava errada nas duas. Se você viu essa frase numa versão antiga, ignore-a e siga o conselho acima que corresponde à sua caixa.

:::

# Ver também

* [VM: placas de rede virtuais](/s/wiki/doc/vm-placas-de-rede-virtuais-2YlKcsEaVa): IOMMU numa máquina virtual
* Volte para [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s)
