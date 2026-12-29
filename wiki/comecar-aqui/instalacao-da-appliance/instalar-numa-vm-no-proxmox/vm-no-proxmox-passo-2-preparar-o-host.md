# VM no Proxmox, passo 2: preparar o host

Três ajustes no próprio servidor Proxmox, feitos uma vez só. Sem eles, os passos seguintes não funcionam.


:::info
**Em poucas palavras:** ligar a IOMMU, reservar memória em páginas grandes e deixar o processador no máximo.

:::

# 1. Ajuste o BIOS do host

Os mesmos ajustes de um servidor físico: VT-d ligado, perfil Performance, C-states desligados. A lista explicada está em [Ajustar o BIOS](/s/wiki/doc/servidor-fisico-passo-2-ajustar-o-bios-toBvea9I61).

# 2. Ligue a IOMMU e reserve hugepages

Abra `/etc/default/grub` no host e deixe a linha assim:

```
GRUB_CMDLINE_LINUX_DEFAULT="quiet intel_iommu=on iommu=pt default_hugepagesz=1G hugepagesz=1G hugepages=16"
```

O que cada parte faz:

* `intel_iommu=on` liga a IOMMU, que permite entregar uma placa à VM. Em processador AMD ela já vem ligada.
* `iommu=pt` deixa o próprio host sem a tradução da IOMMU, que ele não precisa.
* `hugepages=16` reserva 16 GB em **páginas grandes** de 1 GB para a VM. Troque 16 pela memória que a VM vai ter.


:::info
**O que são hugepages?** O processador divide a memória em páginas. Páginas grandes (1 GB em vez de 4 KB) significam menos trabalho de endereçamento a cada pacote. O Prisma usa hugepages dentro da VM, e a VM fica melhor se o host também der a memória dela em hugepages.

:::

Aplique e carregue os módulos que entregam placas às VMs:

```
update-grub
printf 'vfio\nvfio_iommu_type1\nvfio_pci\n' >> /etc/modules
update-initramfs -u -k all
reboot
```

Host com ZFS na raiz? A linha fica em `/etc/kernel/cmdline` e se aplica com `proxmox-boot-tool refresh`.

# 3. Deixe o processador no máximo

```
apt install linux-cpupower
cpupower frequency-set -g performance
```

Esse ajuste se perde a cada reboot do host: ponha o comando no `cron` com `@reboot`.

# Como saber se deu certo

| Comando no host | O que você deve ver |
|-----------------|---------------------|
| `dmesg \| grep -e DMAR -e IOMMU` | `IOMMU enabled` (Intel) ou `AMD-Vi` (AMD) |
| `grep HugePages_Total /proc/meminfo` | o número que você pediu |

# Próximo passo

Escolheu SR-IOV? [Passo 3: criar as VFs](/s/wiki/doc/vm-no-proxmox-passo-3-criar-as-vfs-de-sr-iov-ClLFU2AUKI). Senão, pule para o [Passo 4: criar a VM](/s/wiki/doc/vm-no-proxmox-passo-4-criar-a-vm-5XHvGaI2C3).
