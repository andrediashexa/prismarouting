# Gerência numa VRF própria

Esta página explica como pôr a placa de gerência numa VRF dela. Assim, a rota default da tabela principal fica livre para os assinantes, e a caixa continua respondendo SSH, API e SNMP pelo gateway da gerência. É para quem vai pôr uma caixa em produção com uma rede de gerência separada do uplink, ou já pôs e descobriu que a default dos assinantes não pega.


:::info
**Em poucas palavras:** uma **VRF** é uma tabela de rotas separada dentro da mesma caixa, como um segundo roteador lógico. Você move a placa de gerência e as rotas dela para a VRF `mgmt`. A tabela principal fica só com o que é dos assinantes, e as duas defaults deixam de brigar.

:::

# Por que separar

Na instalação, a caixa recebe um endereço de gerência e um **gateway**. Esse gateway é a rota default dela, e fica na tabela principal. É a mesma tabela em que o dataplane (a parte que encaminha os pacotes) encaminha os assinantes.

Quando você escreve a default dos assinantes no roteamento (`router static`, `0.0.0.0/0 next-hop` para o upstream), as duas defaults disputam a mesma tabela. **A do instalador ganha**: ela entra no Linux com prioridade maior do que qualquer rota do roteamento. O resultado depende da placa de gerência:

| Placa de gerência | O que acontece com os assinantes |
|-------------------|----------------------------------|
| pareada pelo dataplane | o tráfego dos assinantes sai pelo gateway de **gerência** |
| só do Linux       | a default do roteamento fica de lado, e o dataplane fica **sem default nenhuma** para os assinantes: o tráfego para a internet é descartado |

A saída não é apagar a default do instalador: ela é o caminho pelo qual você alcança a caixa. A saída é tirar a gerência da tabela principal. A placa de gerência e as rotas dela vão para uma VRF própria, e a tabela principal fica só com o que é dos assinantes.

Observe no desenho que cada lado tem a sua própria default.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ger["Rede de gerência"]
        NOC["NOC<br/><small>198.51.100.0/24</small>"]
        GW["Gateway da gerência<br/><small>192.0.2.1</small>"]
    end
    A["Assinantes"]
    P(["<b>Prisma</b><br/><small>gerência: VRF mgmt, tabela 100<br/>assinantes: tabela principal</small>"])
    subgraph inet["Internet"]
        UP["Upstream<br/><small>203.0.113.254</small>"]
    end
    NOC -- "SSH, API, SNMP" --> GW
    GW -- "chega pela placa<br/>de gerência" --> P
    A -- "tráfego dos<br/>assinantes" --> P
    P -- "segue a default<br/>da tabela principal" --> UP
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Antes de começar: qual é a sua placa de gerência

A configuração é a mesma para os dois tipos de placa. Mas o que a caixa faz por baixo é diferente, e o que o bloco da interface aceita também:

| A placa de gerência é… | Onde ela aparece | O que o bloco `interface` dela aceita |
|------------------------|------------------|-------------------------------------|
| **pareada pelo dataplane**: a caixa tomou a placa, e o endereço de gerência mora no par Linux que o dataplane mantém para ela (caixa de uma placa só, ou placa nomeada em `system` > `dataplane`) | em `show interface`, como porta do dataplane | `vrf` e o resto do bloco, como qualquer interface |
| **só do Linux**: a placa reservada para o Linux na instalação; numa máquina virtual, normalmente uma virtio ao lado das placas que o dataplane toma | em `show hardware`, embaixo de `Reserved for Linux:` | só `vrf`                            |

Numa placa só do Linux, endereço, MTU e descrição continuam sendo do Linux. O endereço fica onde o instalador o pôs, em `/etc/network/interfaces.d/prisma-routing`, e o `commit check` recusa qualquer coisa além de `vrf` no bloco dela.


:::info
**Placa só do Linux: a partir da 0.155.19.** Até a 0.155.18, o `commit` passava no `commit check` e falhava ao aplicar (`the dataplane does not have it`). Numa caixa mais antiga, atualize antes de seguir esta página.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Gerência em VRF: escrever a configuração](/s/wiki/doc/gerencia-em-vrf-escrever-a-configuracao-bpTRW8tT9M) | As linhas da configuração e o que o `commit check` recusa |
| [Gerência em VRF: aplicar e conferir](/s/wiki/doc/gerencia-em-vrf-aplicar-e-conferir-ZGRXsjOCQx) | `commit confirmed`, `save` e as três conferências |
| [Gerência em VRF: o que chega, o que sai e o boot](/s/wiki/doc/gerencia-em-vrf-o-que-chega-o-que-sai-e-o-boot-2zkDrejfXV) | Por onde sai cada tipo de tráfego da caixa, o cuidado com o IPFIX por UDP e o que o boot refaz |
