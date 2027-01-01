# API de gerência (gRPC) — para quem integra

Esta página é para quem vai escrever um sistema externo (um NMS, um portal, uma automação) que fala com a caixa. Ela diz o que a API oferece, como é ligada, quem pode chamar o quê e como ela se comporta numa atualização. A configuração passo a passo do lado da caixa está em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).


:::info
**Em poucas palavras:** é uma API **gRPC** (pacote `prisma.v1`) sobre **TLS mútuo**, só na rede de gerência, **desligada por padrão**. Ela não é um segundo sistema de configuração: toda chamada é a própria VTY trabalhando, como a conta que o certificado do cliente nomeia.

:::

# O que ela é

**gRPC** é um jeito de um programa chamar funções de outro pela rede, com mensagens de formato fixo. **TLS mútuo** quer dizer que os dois lados apresentam certificado: a caixa prova quem é ao cliente, e o cliente prova quem é à caixa.

A API **não é um segundo sistema de configuração**. Toda chamada de configuração é a VTY trabalhando: o `configure`, as linhas que um operador digitaria, o `commit check`, o `commit`, o `commit confirmed`, o `rollback` e o `save`. Tudo é executado pelo código da VTY e como a conta que o certificado do cliente nomeia. Por isso:

* uma recusa pela API é a recusa da VTY, com as mesmas palavras;
* uma mudança feita pela API aparece no `show running-config` do prompt, e no histórico de revisões em nome da conta;
* o que a VTY não deixa uma conta fazer, a API também não deixa.

| Uso típico | O que a API dá |
|------------|----------------|
| NMS, painel de NOC | Leituras tipadas (interfaces, pools, assinantes, BGP, OSPF, IS-IS, BFD, VRRP, transceivers), um fluxo de contadores e eventos, 24 horas de histórico e o health check padrão do gRPC |
| Portal, interface web | A configuração inteira lida em campos e escrita como linhas da VTY num candidato, com o mesmo `commit` do prompt |
| Automação  | Candidato, validação, `commit confirmed` e confirmação; as ações de sistema (reiniciar, atualizar) para uma conta autorizada |

# Por onde a chamada passa

Observe que o sistema da caixa só repassa a conexão: o TLS termina no servidor da API, e cada chamada vira a VTY rodando como a conta do certificado.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    C["Seu sistema<br/><small>NMS, portal, automação</small>"]
    subgraph caixa["Prisma"]
        H["Sistema da caixa (host)<br/><small>escuta no endereço de gerência</small>"]
        S["Servidor da API<br/><small>contêiner de gerência</small>"]
        V(["<b>VTY</b><br/><small>o mesmo código do prompt</small>"])
        D["Dataplane e roteamento"]
    end
    C -- "gRPC sobre TLS mútuo<br/>porta 50051" --> H
    H -- "repassa a conexão sem abri-la<br/>(pelo backplane)" --> S
    S -- "um processo por conta,<br/>já como a conta" --> V
    V -- "aplica e lê" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class V prisma
    class C ext
```

O host escuta no endereço de gerência e entrega cada conexão, sem abri-la, ao servidor que roda no contêiner de gerência. O TLS termina no servidor; o host não vê o conteúdo.

# Páginas desta parte

| Página | Responde |
|--------|----------|
| [Ligar a API: o bloco api e os certificados](/s/wiki/doc/ligar-a-api-o-bloco-api-e-os-certificados-0nxtlpYY1Q) | Os comandos do bloco `api` e os arquivos de certificado na caixa |
| [A conta do certificado e o root](/s/wiki/doc/a-conta-do-certificado-e-o-root-ABne6uchFn) | Como o certificado vira uma conta, o que é recusado e por que o root fica de fora |
| [Papéis: quem pode chamar o quê](/s/wiki/doc/papeis-quem-pode-chamar-o-que-0QV87Ut3DM) | O que cada papel da VTY permite pela API, e o `WhoAmI` |
| [Os serviços e as leituras](/s/wiki/doc/os-servicos-e-as-leituras-CMaCcvYCPR) | Cada serviço, as leituras tipadas, o `Show`, a telemetria e a tabela de rotas |
| [Configurar pela API: candidato e commit](/s/wiki/doc/configurar-pela-api-candidato-e-commit-URNyE69YRB) | As chamadas de configuração, as regras do candidato e os códigos de recusa |
| [Limites e compatibilidade do contrato](/s/wiki/doc/limites-e-compatibilidade-do-contrato-bS2z9De5Es) | Tempos, prazos, concorrência e como o contrato evolui |
| [Atualização, reinício e health check](/s/wiki/doc/atualizacao-reinicio-e-health-check-7fssODDkH8) | O que o cliente vê numa atualização, o health check por serviço e o rastro do que a API fez |

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — ligar a API passo a passo, com os certificados
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — os papéis e o `operator`, que a API herda
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — o ciclo de configuração que a API percorre
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — as telas que o `Show` repassa, e o `show log`
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a outra porta de um NMS, somente leitura
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que uma atualização faz com a caixa
* [O que roda na caixa](/s/wiki/doc/o-que-roda-na-caixa-NjlUyDUlZD) — o contêiner de gerência e o backplane por onde a API passa
