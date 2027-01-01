# VTY prismash — guia de uso

O `prismash` é a linha de comando (VTY) do Prisma Routing. Esta página mostra como ela é organizada e leva você às páginas de cada grupo de comandos.


:::info
**Em poucas palavras:** a mesma VTY configura o CGNAT **e** o roteamento. Você edita uma cópia de trabalho (a **candidata**), revisa e só então aplica com `commit`. Para a configuração sobreviver a um reinício, grave com `save`.

:::

# Como a VTY é organizada

O modelo é o da configuração candidata, no estilo Juniper. **Candidata** é um rascunho: tudo o que você digita no modo de configuração vai para ela, e não para o equipamento.

O desenho mostra os dois modos e os principais blocos. Repare que cada bloco é um nível dentro do modo de configuração: você entra digitando o nome dele e sobe com `exit`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    O(["<b>Modo operacional</b><br/><small>prisma&gt;</small>"])
    G(["<b>Modo de configuração</b><br/><small>[edit]</small>"])
    subgraph blocos["Blocos (exit sobe)"]
        N["NAT<br/><small>nat, depois cgnat ou nat64,<br/>depois pool NOME</small>"]
        I["Interface<br/><small>interface NOME</small>"]
        R["Roteamento<br/><small>router static, router bgp, ospf...</small>"]
        S["Sistema<br/><small>system, depois dataplane,<br/>cpu, memory, hardware...</small>"]
        X["Outros blocos<br/><small>policy-options, user, snmp-user,<br/>pppoe, aaa</small>"]
    end
    O -- "configure entra;<br/>exit no topo volta" --> G
    G -- "nat" --> N
    G -- "interface" --> I
    G -- "router" --> R
    G -- "system" --> S
    G -- "e outros" --> X
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class O,G prisma
```

A tabela completa de modos e prompts, e como andar entre eles, está em [Modos e prompts da VTY](/s/wiki/doc/modos-e-prompts-da-vty-oAlqKgpCd6).

# O ciclo de trabalho

Toda mudança segue este caminho:

```
configure                    entra em configuração
  ... edições ...            alteram a candidata, não a máquina
show configuration compare   o que mudaria
commit check                 valida sem aplicar
commit                       aplica
exit                         volta ao operacional
save                         grava em disco para sobreviver ao boot
```

**Nada do que você edita chega ao equipamento antes do** `**commit**`**.** Editar é seguro; aplicar é o passo consciente.


:::warning
`**commit**` **não grava em disco: quem grava é** `**save**`**.** Uma configuração aplicada com `commit` e não salva desaparece no próximo boot. São dois passos porque são duas decisões: "passe a valer agora" e "continue valendo depois de reiniciar".

:::

# Páginas deste guia

| Página | O que ela responde |
|--------|--------------------|
| [Modos e prompts da VTY](/s/wiki/doc/modos-e-prompts-da-vty-oAlqKgpCd6) | Em que modo estou e o que o prompt diz |
| [Navegar na VTY: show this, top, up e Ctrl-C](/s/wiki/doc/navegar-na-vty-show-this-top-up-e-ctrl-c-Dq3xePuFDX) | Ver o nível atual, subir e descer na hierarquia, `commit` em qualquer nível e Ctrl-C |
| [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1) | Como o `?` e o TAB ajudam, quais abreviações valem e o que a caixa recusa na hora |
| [Comandos do VTY: operacional, configuração e mudança em massa](/s/wiki/doc/comandos-do-vty-operacional-configuracao-e-mudanca-em-massa-OGgvClehwA) | Os comandos de cada modo, `replace pattern` e `rename` |
| [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) | Ligar matriz e filiais por túneis com eBGP e BFD |
| [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) | Medir perda, latência e jitter e tirar o tráfego de um caminho ruim |
| [SD-WAN: desvio de tráfego por prefixo e DSCP](/s/wiki/doc/sd-wan-desvio-de-trafego-por-prefixo-e-dscp-HOMi2r7wC8) | Mandar um tráfego escolhido por um túnel escolhido |
| [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) | A interface de túnel, as tabelas, MTU e MSS |
| [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox) | O túnel cifrado com chaves WireGuard |
| [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW) | O túnel IKEv2 para outros fabricantes |

# Blocos com página própria

Os blocos com muitas declarações estão documentados à parte, cada um com a tabela completa do que aceita:

| Bloco | Página |
|-------|--------|
| `interface <nome>`: endereços, VLAN, VRF, MTU, MAC, lado do CGNAT, VRRP, OSPF e IS-IS na interface, loopbacks, bundles | [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) |
| `pool <nome>`, dentro de `nat` > `cgnat` | [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) |
| o nível `cgnat`: logging, timeouts globais, memória | [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) |
| `router bgp`, `rpki` | [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) |
| `policy-options`: listas, `policy-statement` e termos, aplicados no BGP, no OSPF e IS-IS e no que vai para a tabela de encaminhamento | [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) |
| `pppoe`: interfaces de acesso, endereços, limites, sessões | [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) |
| `aaa` > `radius`: servidores RADIUS, failover, Disconnect e CoA | [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) |

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7): a VTY aplicada do começo ao fim
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ): endereços, VLAN, VRF e o resto do bloco de interface
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): campo a campo, e quais derrubam sessão
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): vizinhos, peer groups, famílias de endereço, política e RPKI
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m): rotas estáticas, IGPs, contas e o agente SNMP
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA): aplicar, desfazer e gravar
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4): tudo que a caixa mostra
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): tarefas prontas, sem precisar montar do zero
