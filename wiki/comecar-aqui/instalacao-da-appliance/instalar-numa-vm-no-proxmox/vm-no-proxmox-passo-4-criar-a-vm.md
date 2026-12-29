# VM no Proxmox, passo 4: criar a VM

Como criar a VM com o processador, a memória e o disco do jeito que o Prisma precisa. A maioria dos problemas de desempenho em VM vem de algum item desta página.

# O comando

Exemplo de uma VM com 8 vCPUs e 16 GB, para uma placa ligada ao processador 1 do host (o nó NUMA 1):

```
qm create <vmid> --name prisma01 --ostype l26 \
  --machine q35 --cpu host --sockets 1 --cores 8 \
  --memory 16384 --balloon 0 --hugepages 1024 \
  --numa 1 --numa0 cpus=0-7,hostnodes=1,memory=16384,policy=bind \
  --scsihw virtio-scsi-single --scsi0 local-lvm:64,iothread=1,discard=on,ssd=1 \
  --net0 virtio,bridge=vmbr0,firewall=0 \
  --agent enabled=1 --tablet 0 \
  --ide2 local:iso/prisma-routing-<versão>.iso,media=cdrom --boot order='scsi0;ide2'
```

Para saber em qual nó a placa está: `cat /sys/bus/pci/devices/0000:5e:00.0/numa_node`.

# O que cada parte faz

| Parte | Por quê |
|-------|---------|
| `--cpu host` | **a mais importante.** O tipo padrão do Proxmox esconde recursos do processador que o Prisma usa (páginas de 1 GB, AVX2). O tipo `qemu64` é ainda pior: não tem SSE4.2, e sem SSE4.2 o encaminhamento nem inicia |
| `--sockets 1` | a VM inteira num processador só, perto da placa |
| `--balloon 0` | impede o Proxmox de tirar memória da VM com ela rodando |
| `--hugepages 1024` | a memória da VM vem das páginas de 1 GB reservadas no passo 2 |
| `--numa0 ... hostnodes=1,policy=bind` | prende a memória da VM no processador da placa |
| `--machine q35` | necessário para entregar a placa à VM no passo 5 |
| `iothread=1` | o disco ganha uma thread própria e não atrapalha os vCPUs |
| disco de 64 GB | o sistema usa 8 GB e o volume de log 30 GB |
| `--net0 ... firewall=0` | a placa de **gerência**, sem o firewall do Proxmox no caminho |
| `--agent enabled=1` | o Proxmox consegue desligar a caixa direito e fazer backup |

# Quantos vCPUs dar?

Regra prática: a VM toda deve caber nos núcleos físicos livres de **um** processador do host, sem dividir núcleo com outra VM. O passo 7 mostra uma tabela que a própria caixa gera.

# Próximo passo

[Passo 5: entregar a placa à VM](/s/wiki/doc/vm-no-proxmox-passo-5-entregar-a-placa-a-vm-p0U3xkKgbC)
