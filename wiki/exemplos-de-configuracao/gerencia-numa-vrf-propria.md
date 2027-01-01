# Gerência numa VRF própria

Este exemplo põe a placa de gerência e as rotas dela numa VRF. Assim a rota default dos assinantes fica sozinha na tabela principal, e a caixa continua respondendo SSH, API e SNMP pelo gateway da gerência.


:::info
**Em poucas palavras:** uma **VRF** é uma tabela de rotas separada, como um segundo roteador dentro da mesma caixa. A gerência ganha a sua (`mgmt`, tabela 100) com a própria rota default; os assinantes ficam com a tabela principal.

:::

# O cenário

Sem a VRF, a rota default do instalador (o caminho pelo qual você chega à caixa) e a default dos assinantes disputam a mesma tabela, e a do instalador ganha. O tráfego dos assinantes sai pela gerência, ou é descartado. Com a VRF, cada uma tem a sua tabela.

Observe que cada lado tem a própria rota default, em tabelas diferentes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ger["Gerência · VRF mgmt, tabela 100"]
        NOC["NOC<br/><small>198.51.100.0/24</small>"]
        GW["Gateway da gerência<br/><small>192.0.2.1</small>"]
    end
    P(["<b>Prisma</b><br/><small>enp1s0 192.0.2.10/24 na VRF<br/>enp3s0 203.0.113.2/24 na principal</small>"])
    subgraph assin["Assinantes · tabela principal"]
        ISP["Upstream<br/><small>203.0.113.254</small>"]
    end
    NOC -- "SSH, API, SNMP" --> GW
    GW -- "chega pela enp1s0" --> P
    P -- "default dos assinantes pela enp3s0" --> ISP
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# A configuração completa

```
vrf mgmt table 100
interface enp1s0
 description gerencia
 vrf 100
 exit
interface enp3s0
 description uplink
 ipv4 address 203.0.113.2/24
 cgnat outside
 no shutdown
 exit
! routing
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254 description upstream
 exit
system
 management
  vrf mgmt
  exit
 exit
```

O exemplo é o de uma caixa com uma placa só de gerência, que é a do instalador. O endereço da gerência (`192.0.2.10/24`) **não** vai no bloco: ele fica onde o instalador o pôs, e a placa só entra na VRF com ele. Para o SSH responder só na gerência, acrescente `ssh listen-address 192.0.2.10`.

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `vrf mgmt table 100` | Cria a VRF `mgmt`, que usa a tabela de rotas 100 |
| `interface enp1s0` com `vrf 100` | Põe a placa de gerência nessa VRF, com o endereço que o instalador deu |
| `interface enp3s0` | O uplink dos assinantes, na tabela principal, lado de fora do CGNAT (`cgnat outside`) |
| `vrf mgmt` com `ip route ...` | As rotas da gerência: a default e a rede do NOC, as duas pelo gateway `192.0.2.1` |
| `router static` | A default dos assinantes, na tabela principal, pelo upstream |
| `system` > `management` > `vrf mgmt` | Diz que os serviços de gerência da caixa usam essa VRF |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`   | A sua placa de gerência | Em `show hardware`, embaixo de `Reserved for Linux:`, se for só do Linux |
| `vrf mgmt table 100`, `vrf 100` | O nome da VRF e o número da tabela | O número é o mesmo nas duas linhas |
| `192.0.2.1`, `198.51.100.0/24` | O gateway da gerência e a rede de onde você administra a caixa | A rota tem de apontar para um gateway que a placa de gerência alcança |
| `203.0.113.254` | O upstream dos assinantes | A default dos assinantes vai em `router static`, a tabela principal |


:::warning
**Você está mudando o caminho pelo qual chega à caixa.** Aplique com `commit confirmed 10`, abra uma sessão **nova** pelo endereço de gerência e só então confirme com `commit`. Se nada mais alcançar a caixa, em 10 minutos ela desfaz tudo sozinha.

:::


:::info
**O IPFIX por UDP gerado pelo dataplane sai pela tabela principal, sempre**, e não segue a gerência. Um coletor alcançável só pela rede de gerência precisa de rota na tabela principal.

:::

# Como aplicar


1. Entre em `configure` e cole o bloco inteiro.
2. Rode `commit check`. Ele diz o que falta antes de aplicar (por exemplo, `management vrf mgmt: no such VRF here`).
3. Rode `commit confirmed 10`, abra uma sessão nova pela gerência e rode `commit` para confirmar.
4. Rode `save`, só depois de confirmar: um `save` dentro da janela grava uma mudança ainda não confirmada.

# Como saber se deu certo

```
prisma> show running-config
```

* A placa de gerência aparece com `vrf 100`, e o bloco `system` > `management` com `vrf mgmt`.
* Uma conexão **nova** de SSH pelo endereço de gerência abre, e a default dos assinantes (`0.0.0.0/0` para o upstream) está na tabela principal, sozinha.


:::success
A caixa responde por SSH pela VRF de gerência, e o tráfego dos assinantes sai pelo upstream, sem disputar a tabela com a gerência.

:::

# Ver também

* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) — o passo a passo, o que chega e o que sai, e o que sobrevive a um reboot
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — o bloco `vrf` de uma interface
