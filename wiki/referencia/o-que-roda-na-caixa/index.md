# O que roda na caixa

Esta página descreve as partes de uma caixa instalada: os contêineres, a rede interna entre eles, o serviço do sistema que executa o que a VTY pede, e o kernel. Para quem precisa saber onde algo está antes de diagnosticar, ou quer entender o que um comando da VTY realmente toca.


:::info
**Em poucas palavras:** o dataplane, o roteamento, a VTY e o envio de registros rodam cada um num **contêiner** (um ambiente isolado, com limites próprios); o PPPoE roda num quinto, só quando configurado. A VTY não mexe no sistema diretamente: ela **pede** a um serviço do sistema, que só aceita uma lista fechada de ações.

:::

# O desenho

Observe que o login entra pelo sistema da caixa, mas a sessão roda no contêiner de gerência. De lá, a VTY fala direto com o dataplane e o roteamento, e pede ao sistema o que só ele pode fazer.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    L["Você<br/><small>console ou SSH</small>"]
    subgraph caixa["Prisma"]
        B["Sistema da caixa (host)"]
        M(["<b>Plano de gerência</b><br/><small>VTY prismash</small>"])
        P["Serviço de portas<br/><small>prisma-routing-doors</small>"]
        D["Dataplane<br/><small>VPP e o CGNAT</small>"]
        R["Roteamento<br/><small>FRR</small>"]
    end
    L -- "faz login" --> B
    B -- "abre a sessão da VTY<br/>como a sua conta" --> M
    M -- "configura e lê" --> D
    M -- "configura e lê" --> R
    M -- "pede contas, SSH, SNMP, reboot..." --> P
    P -- "executa no sistema" --> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class M prisma
```

# Desde quando

* Desde a versão 0.117, o dataplane e o roteamento rodam como contêineres.
* Desde a 0.138, a VTY roda num terceiro.
* Desde a 0.149, os registros que vão ao coletor saem de um quarto.

Os quatro são iniciados juntos, a cada boot, pelo serviço `prisma-routing-containers`. Um quinto, o do PPPoE, só sobe quando a configuração tem PPPoE.

# Páginas desta parte

| Página | Responde |
|--------|----------|
| [Dataplane, roteamento e gerência: os contêineres principais](/s/wiki/doc/dataplane-roteamento-e-gerencia-os-conteineres-principais-B8UUGC0B0U) | O que cada um guarda, que rede usa, o que divide com o sistema e o que acontece quando para |
| [Registros e PPPoE: os contêineres auxiliares](/s/wiki/doc/registros-e-pppoe-os-conteineres-auxiliares-jQ9BE3L8Rc) | O contêiner que envia os registros ao coletor e o do PPPoE |
| [O backplane: a rede interna 128.0.0.0/8](/s/wiki/doc/o-backplane-a-rede-interna-1280008-HkbgcZjq7K) | Como os contêineres falam com o sistema, e por que isso fica numa VRF |
| [O serviço de portas do sistema](/s/wiki/doc/o-servico-de-portas-do-sistema-oL9bqmlWc2) | O que a VTY pede ao sistema, quem pode pedir e onde fica o registro |
| [start shell e quando a gerência não está no ar](/s/wiki/doc/start-shell-e-quando-a-gerencia-nao-esta-no-ar-d6CsGAIjke) | Onde o shell cai, para onde vai o login se o contêiner cair, e como voltar às unidades do systemd |
| [O kernel da caixa](/s/wiki/doc/o-kernel-da-caixa-D7IKiXGdT5) | De onde vem o kernel, o que fica de fora e como ele é atualizado |

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — onde cada conta cai e o que cada papel alcança
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — os comandos que o serviço de portas executa
* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) — a mídia que traz o kernel
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que o pacote de atualização traz e o que não traz
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — o autoteste de boot
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — o servidor da API do lado de quem integra
