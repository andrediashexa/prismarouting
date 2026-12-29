# VM no Proxmox, passo 6: instalar o Prisma na VM

Com a VM montada, é hora de instalar. Como num servidor físico, a caixa precisa reiniciar **duas** vezes.

# 1. Instale

Ligue a VM, abra o console no Proxmox e digite `install`. Na pergunta da **placa de gerência**, escolha a placa virtio do `net0`. As perguntas estão explicadas em [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

Depois, tire a ISO da VM:

```
qm set <vmid> --ide2 none
```

# 2. Reinicie mais uma vez

```
prisma> system reboot
```


:::warning
**Por que dois boots?** No primeiro, a caixa estuda a VM e calcula o melhor ajuste. Ele só vale no boot seguinte. Não teste desempenho antes disso.

:::

# Como saber se deu certo

As mensagens do boot, no console, não têm nenhuma linha `[FAIL]`, e você consegue entrar com a senha definida na instalação.

# Próximo passo

[Passo 7: fixar os núcleos](/s/wiki/doc/vm-no-proxmox-passo-7-fixar-os-nucleos-FXTFT1OWu9)
