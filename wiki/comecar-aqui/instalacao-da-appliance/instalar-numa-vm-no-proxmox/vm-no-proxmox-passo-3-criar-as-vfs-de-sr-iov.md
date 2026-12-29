# VM no Proxmox, passo 3: criar as VFs de SR-IOV

Só para quem escolheu SR-IOV no passo 1. Aqui você divide a placa física em VFs e prepara a que vai para o Prisma.

# 1. Crie as VFs

Veja quantas VFs a placa aceita, e crie quantas precisar (no exemplo, 4):

```
cat /sys/class/net/enp94s0f0/device/sriov_totalvfs
echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
```

# 2. Prepare a VF do Prisma

```
ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

O que cada opção faz:

* `mac` fixa o endereço MAC da VF, para ele não mudar a cada reboot do host.
* `trust on` deixa o Prisma usar recursos que um roteador precisa, como endereços MAC extras.
* `spoofchk off` deixa a VF enviar quadros com um MAC diferente do dela.


:::warning
**Os dois últimos são obrigatórios num par ativo/standby.** O par responde com um MAC virtual do VRRP (`00:00:5e:00:01:<vrid>`). Sem `trust on` e `spoofchk off`, a placa descarta esse tráfego e a troca de caixa não funciona.

:::

Não configure VLAN na VF se o Prisma vai cuidar das VLANs: deixe a etiqueta com o roteador.

# 3. Faça as VFs voltarem depois de um reboot

As VFs somem quando o host reinicia. Para recriá-las sozinhas, ponha os comandos em `/etc/network/interfaces`, na porta física:

```
auto enp94s0f0
iface enp94s0f0 inet manual
    mtu 9000
    post-up echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
    post-up ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

A porta física precisa estar ligada e ter MTU igual ou maior que a usada no Prisma.

# Como saber se deu certo

```
lspci -nn | grep -i "virtual function"
```

As VFs aparecem na lista. Anote o endereço da VF do Prisma (algo como `0000:5e:10.0`): ele vai ser usado no passo 5.

# Próximo passo

[Passo 4: criar a VM](/s/wiki/doc/vm-no-proxmox-passo-4-criar-a-vm-5XHvGaI2C3)
