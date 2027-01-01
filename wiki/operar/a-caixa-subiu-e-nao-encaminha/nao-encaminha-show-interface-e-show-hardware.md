# Não encaminha: show interface e show hardware

Duas telas mostram o que a caixa tem: `show interface` diz o que o dataplane tem, e `show hardware` diz o que o Linux tem. Esta página explica como lê-las quando a caixa não encaminha.

# 2. O que o dataplane tem: `show interface`

```
show interface
```

Se o dataplane não tem nenhuma porta além da interna dele, a tela começa por `the dataplane has no interface to forward on:`, seguido do motivo. O motivo é lido dos mesmos arquivos que o autoteste lê:

| Motivo | O que fazer |
|--------|-------------|
| `DPDK is off until hugepages exist, so no NIC can be claimed yet.` | primeiro boot: reinicie |
| `the dataplane is off on the installation medium, and a reboot does not change that: nothing here survives one.` | você está na mídia de instalação: `install` põe o Prisma Routing num disco |
| `no interface was named, so VPP was given no NIC.` | [nomeie a placa](/s/wiki/doc/nao-encaminha-nomear-a-placa-e-reiniciar-o-dataplane-ESuABWlPSE) |
| `'<nome>' was named and VPP was given no NIC.` | a placa nomeada não existe, não tem endereço PCI, ou carrega a rota padrão e não deu para ler o caminho de volta dela. Confira o nome em `show hardware` |
| `'<endereço PCI>' is named in the startup configuration and the dataplane does not have it.` | a placa foi entregue e o dataplane não a tem; as linhas de baixo dizem o driver. Veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam) |

Se a porta aparece, olhe o estado dela:

* `error` é uma porta que o driver da placa se recusou a iniciar. Veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam).
* Uma placa instalada com a caixa ligada aparece com a nota de que encaminha por AF_XDP até o dataplane reiniciar. **AF_XDP** é um caminho mais lento, que passa pelo kernel do Linux.

# 3. O que o Linux tem: `show hardware`

```
show hardware
```

A tela lista as placas **como o Linux as tem**: nome, endereço PCI, driver, estado do link e velocidade, com o MAC e o que acontece com cada placa quando ela for entregue ao dataplane. A placa que carrega a rota padrão vem marcada com `*** carries the DEFAULT ROUTE ***`.

* **Antes da lista**, a tela diz o que o dataplane já tem. Uma placa que o dataplane tomou não aparece mais para o Linux e, por isso, não está na lista. Se o dataplane não tem nada, ela repete o motivo de `show interface`.
* **No fim**, diz quais placas a caixa tomou por conta própria, qual poupou para o Linux, e qual está esperando o próximo boot.

É aqui que se confere se a placa existe para o Linux. Uma placa que não aparece nem aqui nem no dataplane não existe para esta caixa: confira a máquina virtual ou o slot.

# Próximo passo

[Não encaminha: o dataplane desistiu](/s/wiki/doc/nao-encaminha-o-dataplane-desistiu-KB0M4HaOKG)
