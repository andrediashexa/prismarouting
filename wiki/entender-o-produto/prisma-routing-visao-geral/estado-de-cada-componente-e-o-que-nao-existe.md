# Estado de cada componente e o que não existe

Esta página diz o que já foi verificado em cada parte do produto, o que ainda não foi medido e o que o produto decidiu não fazer. Útil para quem avalia a caixa.


:::info
**Em poucas palavras:** tradução, roteamento, logging, VTY, appliance e o par ativo/standby estão verificados. **Vazão em bits por segundo não foi medida.** Sincronismo de sessão e log por fluxo não existem, por decisão.

:::

# Estado por componente

| Componente | Estado |
|------------|--------|
| Núcleo de mapeamento determinístico | Verificado contra o modelo de referência em Python, mapeamento a mapeamento, o pool inteiro |
| Dataplane (tradução, handoff, modo BPA, fragmentos, erros ICMP, estado TCP) | Verificado com tráfego injetado e real |
| Roteamento (BGP, OSPF, IS-IS, BFD, política de roteamento) | Verificado: as rotas chegam à FIB do VPP (a tabela de encaminhamento do dataplane) |
| Logging IPFIX (UDP e TCP) | Verificado com coletor decodificando |
| VTY (`prismash`) | Candidata, `commit`, `rollback`, papéis; cada linha é recusada onde é digitada, inclusive as de roteamento |
| Appliance (ISO, kernel, contêineres, tuning) | Cada versão que publica ISO é instalada num disco e reinicializada a partir dele antes de sair, também numa máquina virtual sem páginas de 1 GB; o self-test reporta pronto |
| **Alta disponibilidade** | **Ativo/standby implementado** (detalhes abaixo) |
| **Throughput** | **Bits por segundo NÃO medidos** (detalhes abaixo) |

## Alta disponibilidade

O par ativo/standby usa **VRRP** (o protocolo que deixa duas caixas dividirem um mesmo endereço de gateway) na interface do dataplane, em IPv4 e em IPv6. Um pool NAT64 também troca de caixa.

O teste de aceitação passa nas três falhas: uplink arrancado, dataplane parado e dataplane morto. Todo assinante mantém endereço público e bloco. Sessões **não** são sincronizadas: conexões em curso caem.

## Throughput

Medir bits por segundo exige uma placa que o DPDK dirija nativamente. O que está medido é o custo de cada pacote, em ciclos de CPU, nos nós de tradução.


:::info
**Números medidos em máquina virtual não são capacidade.** Com placa virtio, o que se mede é o hipervisor, não a caixa. Nenhum número de vazão é afirmado até ser medido em placa real.

:::

# Ausências deliberadas

Não são lacunas: são decisões registradas.

| O que não existe | Por quê |
|------------------|---------|
| **Sincronismo de sessão entre as caixas de um par** | O custo: numa caixa de 200 mil assinantes, replicar toda criação e remoção de sessão é um fluxo comparável ao próprio log. O ativo/standby existe e preserva endereço e bloco; conexões em curso caem |
| **Números de throughput** | Nada é afirmado sem medição em hardware |
| **Log por fluxo** | Recusado. É exatamente o que o bloco de portas existe para evitar |
| **NPTv6 e DPI** além do que um ALG precisa reescrever | Fora de escopo |
| **Migração graciosa de pool** | Daria dois mapeamentos para um assinante, e a aritmética reversa não saberia distingui-los |

O projeto permanece em `0.x.x` até ser declarado pronto para produção. Mudanças incompatíveis são permitidas e vêm anunciadas.

# Ver também

* [Prisma Routing — visão geral](/s/wiki/doc/prisma-routing-visao-geral-cNtWoccoy5)
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — o par, o que a troca preserva e o que ela derruba
