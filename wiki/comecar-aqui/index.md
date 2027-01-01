# Começar aqui

Esta página leva você do zero a um CGNAT traduzindo tráfego, em três passos. Se é a sua primeira vez com o produto, siga na ordem. Se já sabe o que quer, a segunda tabela leva direto ao assunto.


:::info
**Em poucas palavras:** dimensione a máquina, instale a ISO e configure. Cada passo tem uma página própria.

:::

# Os três passos

| Passo | Página | O que ela responde |
|-------|--------|--------------------|
| 1\. Dimensionar | [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE) | A máquina mínima, quantos endereços públicos e quanto log, em uma tela |
| 2\. Instalar | [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) · guias para [servidor físico](/s/wiki/doc/instalar-num-servidor-fisico-hruYN1ZI6p) e [VM no Proxmox](/s/wiki/doc/instalar-numa-vm-no-proxmox-f4UamIfngJ) | Como a ISO instala, o que ela pergunta e como automatizar |
| 3\. Configurar | [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7), depois [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) | Da ISO ao prompt, e do prompt ao primeiro assinante traduzido, com a tela que a caixa mostra em cada passo |

Prefere começar de uma configuração pronta? Os [Exemplos de configuração](/s/wiki/doc/exemplos-de-configuracao-jwBau5yesM) trazem cada cenário inteiro, para copiar e ajustar.

Vai ter assinantes PPPoE na própria caixa? Siga [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs): da porta de acesso ao primeiro assinante autenticado no RADIUS (o servidor que confere usuário e senha).


:::info
**Antes de instalar, decida se a caixa vai ser administrada pela rede.** Uma caixa nova é configurada no console. O dataplane (a parte que encaminha os pacotes) fica com todas as placas que ela tem.

Se você vai acessar a caixa por `ssh` depois do primeiro reboot, informe na instalação qual é a placa de gerência. É a única que o dataplane não toma para si. Numa caixa de uma placa só, o dataplane fica com essa placa mesmo assim, e o endereço de gerência vai junto com ela.

:::

# Quando precisar de mais fundo

| Página | O que ela responde |
|--------|--------------------|
| [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) | Núcleos, memória, buffers e o detalhe de cada conta |
| [Rodar o Prisma Routing numa máquina virtual](/s/wiki/doc/rodar-o-prisma-routing-numa-maquina-virtual-4l9Vu3QoL5) | Memória, CPU, placas virtio, páginas de 1 GB, o agente do QEMU, desligar pela VTY e o que uma medição numa VM mede |
| [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz) | Qual placa a caixa toma sozinha e como escolher outra |
| [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) | Onde você cai ao entrar, e quem pode mudar o quê |

# Ver também

* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): depois que estiver no ar
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X): `system upgrade`, e o que fazer antes do próximo reboot
* [Determinístico e BPA: conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa): por que o mapeamento é uma conta e não uma tabela
