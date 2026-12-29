# VM no Proxmox, passo 5: entregar a placa à VM

Como ligar a placa de tráfego na VM, conforme o jeito escolhido no passo 1.

# Placa inteira ou VF de SR-IOV

Use o endereço PCI da placa (ou da VF, anotado no passo 3):

```
qm set <vmid> --hostpci0 0000:5e:00.0,pcie=1
qm set <vmid> --machine q35,viommu=intel
```

A segunda linha dá à VM uma **IOMMU virtual**. Com ela, o Prisma controla a placa pelo modo mais seguro (`vfio-pci`).


:::warning
**Com VF de SR-IOV, a IOMMU virtual é obrigatória.** Sem ela, o Prisma usa outro modo (`uio_pci_generic`), que não aceita VFs, e a placa não entra no encaminhamento. Placas NVIDIA ConnectX são a exceção: funcionam com ou sem.

:::

Prefere usar nomes em vez de endereços? Em *Datacenter → Resource Mappings → PCI Devices* dê um nome à placa e use `--hostpci0 mapping=<nome>,pcie=1`.

# Placa virtual (virtio)

```
qm set <vmid> --net1 virtio,bridge=vmbr1,queues=8,firewall=0,mtu=1
```

| Parte | Por quê |
|-------|---------|
| `queues=8` | uma fila por worker. Com uma fila só, um único worker recebe todo o tráfego, por mais vCPUs que a VM tenha |
| `firewall=0` | menos uma etapa no caminho de cada pacote |
| `mtu=1` | a placa usa a MTU da bridge. Para MTU maior, aumente antes na bridge e na porta física |

# Próximo passo

[Passo 6: instalar o Prisma na VM](/s/wiki/doc/vm-no-proxmox-passo-6-instalar-o-prisma-na-vm-TAsCXsK37P)
