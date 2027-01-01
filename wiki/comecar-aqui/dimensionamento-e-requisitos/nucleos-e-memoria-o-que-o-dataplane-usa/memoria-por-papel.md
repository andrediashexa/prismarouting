# Memória por papel

Esta página mostra como a RAM da caixa se divide entre o dataplane e o plano de controle, e como mudar essa divisão em `system` > `memory`.

# Os dois lados da RAM

* As **hugepages** (páginas grandes de memória, reservadas no boot) são do dataplane: a memória do CGNAT (sessões e assinantes), os buffers de pacote e uma folga.
* O **resto** é do plano de controle: o sistema, o roteamento, o SSH, a VTY e os containers.

Uma hugepage nunca é devolvida para ninguém. Então o que o plano de controle tem garantido é exatamente a RAM que não virou hugepage.

# Os comandos

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Comando | O que faz | Sem ele |
|---------|-----------|---------|
| `system memory control-plane <GB>` | A RAM que o plano de controle mantém, fora das hugepages | Um quarto da RAM, no mínimo 2 GB |
| `system memory buffers <n>` | Quantos buffers de pacote por nó NUMA (cada parte da máquina com seus núcleos e sua memória) | 16384 por worker |
| `nat cgnat memory <GB>` | A memória das sessões e dos assinantes do CGNAT | Calculada pela meta de assinantes |

Uma tabela BGP completa ocupa uns 840 MB no bgpd e uns 550 MB no zebra, medidos. Uma caixa que recebe duas tabelas completas e ainda serve consultas quer mais do que o padrão numa máquina pequena. Se a soma pedida passar do que a RAM dá, o boot limita as hugepages e diz isso no relatório.


:::info
A mudança vale no boot seguinte, porque as hugepages são reservadas na linha de comando do kernel.

:::

# Como saber se deu certo

`show system memory` mostra lado a lado o configurado e o que este boot tem:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

# Próximo passo

[O arquivo de ajuste tune.env](/s/wiki/doc/o-arquivo-de-ajuste-tuneenv-Ie6uWxpl0v)
