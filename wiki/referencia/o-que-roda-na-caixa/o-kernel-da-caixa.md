# O kernel da caixa

Esta página diz de onde vem o kernel da caixa, o que ficou de fora dele e como ele chega a uma caixa instalada.


:::info
**Em poucas palavras:** é o kernel do Debian 12, recompilado pelo Prisma Routing sem os módulos que um roteador não usa. Ele só muda com uma **instalação nova**: o `system upgrade` não traz kernel.

:::

# O que é

O kernel da caixa é **o do Debian, recompilado pelo Prisma Routing**: o mesmo código-fonte, com os patches e a configuração do Debian. Muda o nome e saem os módulos que um roteador não usa.

|     |     |
|-----|-----|
| Base | O pacote-fonte `linux` do Debian 12 (6.1.190 na versão atual) |
| Como aparece | `uname -r` termina em `-prisma` |
| O que fica de fora | Som, Wi-Fi, Bluetooth, NFC, captura de vídeo e TV, joysticks, mesas digitalizadoras, telas de toque, radioamador, CAN, 802.15.4, modems celulares, FireWire, sensores industriais, placas de vídeo dedicadas AMD e NVIDIA, e os drivers em estágio experimental |
| O que **sempre** fica | Todo driver de placa de rede, de armazenamento, virtio, vfio, uio, InfiniBand/RDMA e de hipervisor. O kernel não é gerado se faltar qualquer módulo desses que o Debian traz |

# Ler a versão

Num shell do sistema:

```
uname -r
```

A resposta é a versão do kernel seguida de `-prisma`, por exemplo `6.1.190-prisma`.

# Como o kernel é atualizado


:::info
**Um kernel novo só chega com uma instalação nova.** O pacote de atualização (`system upgrade`) não traz kernel: a caixa atualizada continua com o kernel da mídia de onde foi instalada.

:::

* As correções de segurança do kernel do Debian chegam quando uma mídia nova as traz.
* A própria liberação de uma versão é recusada se o kernel dela já foi substituído pelo Debian.
* O `apt` não traz o kernel do Debian de volta ao lado deste.

# Ver também

* [O que roda na caixa](/s/wiki/doc/o-que-roda-na-caixa-NjlUyDUlZD) — a visão geral
* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) — a mídia que traz o kernel
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que o pacote de atualização traz e o que não traz
