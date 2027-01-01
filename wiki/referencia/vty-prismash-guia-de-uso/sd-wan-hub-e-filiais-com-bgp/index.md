# SD-WAN: hub e filiais com BGP

Esta página mostra como ligar uma matriz e suas filiais por túneis com eBGP e BFD, com dois hubs. É para quem desenha e configura o hub e as filiais; as filiais podem ser caixas Prisma ou roteadores de outro fabricante.


:::info
**Em poucas palavras:** cada site tem um AS privado e fala eBGP com os dois hubs por túneis. Uma filial chega a outra através do hub. A perda de um túnel ou de um hub move o tráfego em menos de um segundo (graças ao BFD). Uma política impede que algo passe entre a rede de dentro dos túneis e a rede dos provedores.

:::

Esta página parte do princípio de que os túneis existem. Como se faz um túnel está em [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) e [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox); os comandos de BGP, um a um, estão em [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).

Alguns termos:

* **Hub**: o site central (a matriz), onde os túneis das filiais chegam.
* **eBGP**: BGP entre sistemas autônomos (AS) diferentes.
* **BFD**: protocolo que descobre em fração de segundo que o outro lado parou de responder.

# O desenho

Repare que cada filial tem um túnel para cada hub, e que só o hub A fala com o provedor neste exemplo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    ISP["Provedor<br/><small>192.0.2.254, AS 64500</small>"]
    subgraph hubs["Matriz: dois hubs"]
        HA(["<b>Hub A, principal</b><br/><small>AS 4200000001</small>"])
        HB(["<b>Hub B, reserva</b><br/><small>AS 4200000002<br/>anuncia com prepend</small>"])
    end
    subgraph filiais["Filiais"]
        B1(["<b>Filial 1, Prisma</b><br/><small>AS 4200000011</small>"])
        B2["Filial 2, outro fabricante<br/><small>AS 4200000012</small>"]
    end
    ISP -- "eBGP fora dos túneis:<br/>nada do overlay passa" --- HA
    B1 == "túnel: eBGP + BFD" ==> HA
    B2 == "túnel: eBGP + BFD" ==> HA
    B1 -. "túnel de reserva" .-> HB
    B2 -. "túnel de reserva" .-> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class HA,HB,B1 prisma
    class ISP ext
```

* **Um AS privado por site**, da faixa 4200000000-4294967294 (RFC 6996), e **eBGP** em todo túnel. Todo fabricante fala, roda sobre qualquer túnel porque é unicast, e o próprio AS path impede laços através dos hubs.
* **BFD em toda sessão**, para que um caminho morto seja descoberto em menos de um segundo, e não no fim do hold time do BGP.
* **O hub não cita nenhuma filial.** Ele aceita toda sessão vinda dos endereços dos túneis, por uma *faixa de escuta*; acrescentar uma filial só mexe na filial.
* **O hub A é o principal**: o hub B anuncia com o seu AS repetido uma vez (*prepend*), então os dois sentidos preferem o hub A, e o hub B só carrega tráfego quando o hub A não pode.

# Os endereços do exemplo

| Site | AS  | LAN | Endereços dos túneis |
|------|-----|-----|----------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, um /30 por filial (o hub é `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, do mesmo jeito |
| Filial 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 para o hub A, 10.255.2.2 para o hub B |
| Filial 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 para o hub A, 10.255.2.6 para o hub B |

# Os passos, em ordem

| Página | O que ela responde |
|--------|--------------------|
| [Hub e filiais: a política que separa dentro e fora](/s/wiki/doc/hub-e-filiais-a-politica-que-separa-dentro-e-fora-BxIsrTXKl6) | A política que digita em toda caixa, e o que muda em filial e no hub B |
| [Hub e filiais: configurar o hub e as filiais](/s/wiki/doc/hub-e-filiais-configurar-o-hub-e-as-filiais-kYlmYVHkOp) | O BGP do hub, de uma filial Prisma e o que pedir a uma filial de outro fabricante |
| [Hub e filiais: falhas, OSPF e como conferir](/s/wiki/doc/hub-e-filiais-falhas-ospf-e-como-conferir-HktFp2RJwh) | Quanto tráfego uma falha custa, OSPF sobre túnel e o que olhar no fim |

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): faixas de escuta, peer groups e cada sentença de vizinho
* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE): tudo o que uma política aceita
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): os túneis e a VRF de underlay
* [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox): o túnel cifrado
* [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW): o túnel para um roteador de outro fabricante
* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi): medir perda, latência e jitter de cada túnel e tirar o tráfego de um caminho ruim
