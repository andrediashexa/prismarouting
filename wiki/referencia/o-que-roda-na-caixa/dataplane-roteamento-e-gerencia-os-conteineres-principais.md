# Dataplane, roteamento e gerência: os contêineres principais

Esta página descreve os três contêineres principais da caixa: o que cada um guarda, que rede usa e o que divide com o sistema.


:::info
**Em poucas palavras:** o dataplane e o roteamento usam a rede do próprio sistema, porque precisam ver as placas. A gerência (a VTY) não tem rede nenhuma além do backplane: por isso `ping` e `traceroute` saem pelo sistema.

:::

# Dataplane

|     |     |
|-----|-----|
| O que guarda | O VPP, o DPDK e o CGNAT: as placas pegas, os pools, as sessões e os blocos de portas de cada assinante |
| Rede | A do próprio sistema: as placas do dataplane são espelhadas no Linux com o mesmo nome, e o roteamento precisa vê-las |
| O que divide com o sistema | As **hugepages** (páginas grandes de memória, que poupam trabalho ao processador), a configuração do dataplane (só leitura), o socket da sua linha de comando e o diretório de logs `/var/log/prisma-routing` |
| Privilégios | Não roda privilegiado: recebe só as capacidades que foram medidas como necessárias, e o nó de dispositivo da placa que o boot escolheu |
| Quando para | Fecha no log de retenção os blocos que está segurando **antes** de o VPP receber o sinal de parada; o prazo de parada é de 30 segundos |
| Quando desiste | Depois de cinco tentativas o contêiner fica parado. A caixa devolve as placas ao Linux e grava o motivo em `/var/log/prisma-routing/why-the-dataplane-stopped`, que sobrevive a um reboot |

# Roteamento (FRR)

|     |     |
|-----|-----|
| O que guarda | Os daemons do FRR: BGP, OSPF, IS-IS, BFD, rotas estáticas |
| Rede | A do próprio sistema, pelo mesmo motivo: o FRR roteia pelas interfaces que o dataplane espelha no Linux |
| O que divide com o sistema | `/etc/frr`, a configuração de roteamento, e o diretório dos sockets do FRR; e, para o SNMP dos protocolos de roteamento, o socket do agente SNMP e a configuração dele, só para leitura |
| Reinício | Volta sozinho se cair, a menos que alguém o tenha parado |

# Plano de gerência (a VTY)

|     |     |
|-----|-----|
| O que guarda | A VTY `prismash` e os clientes que ela usa para falar com o dataplane e com o FRR. Não roda nenhum daemon, a não ser o servidor da [API de gerência](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) quando ela está ligada (`api enabled yes`); o sistema a expõe no endereço de gerência e repassa as conexões pelo backplane |
| Rede | **Nenhuma**, além de uma única ligação ao [backplane](/s/wiki/doc/o-backplane-a-rede-interna-1280008-HkbgcZjq7K), em 128.0.0.2. Não alcança a internet nem a rede de gerência |
| O que divide com o sistema | A configuração da caixa e as suas revisões (`/etc/prisma-routing`), os sockets do dataplane e do FRR, `/var/log/prisma-routing`, e as contas do sistema, **só para leitura** |
| O que lê do sistema | Placas, barramento PCI, processadores, memória, rotas e o arquivo de ajuste do dataplane, tudo **só para leitura**. Por isso `show hardware`, `show interface` e `show system cpu` respondem ali o mesmo que no sistema |
| Como você entra | Cada login cai ali **como a própria conta**, com o mesmo papel que teria no sistema: uma conta só de leitura continua só de leitura |

## O que roda no sistema, não no contêiner

* `ping`, `traceroute` e `mtr` digitados na VTY saem pelo sistema, porque a rede do contêiner termina no backplane.
* `install`, `system upgrade` e `system dataplane restart` também rodam no sistema, com a VTY do sistema no seu terminal.

# Próximo passo

* [Registros e PPPoE: os contêineres auxiliares](/s/wiki/doc/registros-e-pppoe-os-conteineres-auxiliares-jQ9BE3L8Rc)
