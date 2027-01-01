# Arquitetura: o que roda em cada contêiner

Esta página mostra como as partes da caixa se dividem. Útil para entender onde cada comando age e o que continua de pé quando uma parte falha.


:::info
**Em poucas palavras:** sobre um sistema base Debian 12 com kernel próprio, o dataplane, o roteamento e a gerência rodam cada um no seu **contêiner** (um ambiente isolado, com seus próprios limites). O operador sempre entra pela VTY única, o `prismash`.

:::

# O desenho

Observe que o tráfego dos assinantes só passa pelo dataplane. A gerência configura as outras partes, mas não fica no caminho dos pacotes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    SUB["Assinantes<br/><small>100.64.0.0/10</small>"]
    OP["Operador<br/><small>console ou SSH</small>"]
    subgraph BOX["Appliance Prisma Routing"]
        VTY["Gerência<br/><small>prismash, a VTY única</small>"]
        HOST["Sistema base<br/><small>contas, SSH, SNMP, reboot</small>"]
        VPP(["<b>Dataplane</b><br/><small>VPP/DPDK + CGNAT</small>"])
        FRR["Roteamento<br/><small>FRR: BGP, OSPF, IS-IS, BFD</small>"]
    end
    NET["Internet"]
    COL[("Coletor")]
    SUB -- "tráfego pela LAN" --> VPP
    VPP -- "tráfego traduzido pela WAN" --> NET
    OP -- "faz login" --> VTY
    VTY -. "configura" .-> VPP
    VTY -. "configura" .-> FRR
    VTY -. "pede mudanças do sistema" .-> HOST
    FRR -- "instala rotas (linux_cp)" --> VPP
    VPP -. "registros IPFIX (RFC 8158)" .-> COL
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class VPP prisma
    class COL ext
```

# O papel de cada parte

* **O dataplane** faz o encaminhamento e a tradução. As placas que ele usa saem do Linux e passam a ser dele.
* **O roteamento** é o FRR. Ele enxerga cada interface do dataplane por um par no Linux (`linux_cp`) e instala as rotas na tabela de encaminhamento do dataplane.
* **A gerência** é onde o `prismash` roda: a VTY única, que configura CGNAT, interfaces, roteamento e o sistema pela mesma interface. Cada login entra nela com a própria conta e o próprio papel.
* **O sistema base** guarda o que o contêiner de gerência não pode fazer sozinho: contas, SSH, SNMP, resolvedores, reinício e desligamento. A VTY **pede** essas mudanças a um serviço do host, que só aceita uma lista fechada de comandos.
* O `start shell`, restrito a administradores, abre um shell **no sistema base**, não no contêiner.

## Dois contêineres auxiliares

* **Registros para o coletor.** Os registros de bloco que vão ao coletor por TCP, e normalmente também o IPFIX por UDP, saem de um contêiner próprio, com memória limitada. Assim um coletor lento, ou a reposição de um arquivo de transbordo, não custa pacotes ao dataplane. Sem esse contêiner no ar, o dataplane volta a enviá-los ele mesmo em cerca de um segundo.
* **PPPoE.** Quando configurado, roda num quinto contêiner, com limites de memória próprios. Uma falha dele não leva junto o encaminhamento, o roteamento nem a VTY. Uma caixa sem PPPoE não o inicia.

# Como a VTY fala com o dataplane

Toda mudança no dataplane vai pela **API binária** dele, por uma conexão aberta no início de cada sessão da VTY e mantida enquanto ela dura. Não vai pela linha de comando de texto do dataplane, que sai com código zero mesmo quando falha.


:::info
Se o contêiner de gerência não estiver de pé, o login cai na VTY do próprio sistema base, como antes. Uma caixa com esse contêiner parado continua acessível.

:::

# Ver também

* [Prisma Routing — visão geral](/s/wiki/doc/prisma-routing-visao-geral-cNtWoccoy5)
* [Estado de cada componente e o que não existe](/s/wiki/doc/estado-de-cada-componente-e-o-que-nao-existe-MPdymz6UMl)
