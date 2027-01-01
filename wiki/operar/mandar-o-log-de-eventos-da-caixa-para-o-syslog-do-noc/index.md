# Mandar o log de eventos da caixa para o syslog do NOC

Esta página é para quem quer ver no syslog do NOC o que acontece na caixa, sem precisar entrar nela: commits, reinícios e a causa deles, enlaces, módulos, sessões BGP e BFD, pools sem bloco, logins.


:::info
**Em poucas palavras:** a caixa guarda um **registro de eventos** (cerca de 3000 eventos). Você lê com `show log` e manda para até quatro coletores syslog com `system` > `logging`. Prefira TCP: nada se perde enquanto o coletor está fora.

:::


:::warning
**Isto não é a exportação dos registros do CGNAT.** Quem usou qual IP público e porta, para responder a um ofício, sai por `nat` > `cgnat` > `logging` (IPFIX ou syslog). Isso está em [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) e [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC). O log de eventos desta página **não leva** nenhum registro de conexão: configurar só `system` > `logging` deixa a caixa sem a guarda que a lei pede.

:::

# Dois registros, duas configurações

A caixa tem dois fluxos de log que não se misturam. Uma configuração nunca mexe na outra, e nenhum carrega as linhas do outro. Mande cada um para um coletor diferente: o do NOC e o da guarda legal.

Observe no desenho que cada fluxo tem a sua configuração e o seu destino.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Na caixa"]
        R(["<b>Registro de eventos</b><br/><small>commits, reinícios, enlaces,<br/>BGP, BFD, pools, logins</small>"])
        D(["<b>Dataplane</b><br/><small>blocos do CGNAT</small>"])
    end
    O["Operador na VTY"]
    N[("Syslog do NOC")]
    C[("Coletor da<br/>guarda legal")]
    R -- "show log<br/>monitor log" --> O
    R -- "system &gt; logging" --> N
    D -- "nat &gt; cgnat &gt; logging" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class R,D prisma
    class N,C ext
```

|     | Log de eventos (esta página) | Registros do CGNAT |
|-----|------------------------------|--------------------|
| O que diz | o que aconteceu com a caixa  | quem segurava qual IP público e porta |
| Para que serve | operação, NOC, auditoria interna | resposta a ofício, guarda de um ano |
| Onde se configura | `system` > `logging`         | `nat` > `cgnat` > `logging` |
| Na própria caixa | `show log`, `monitor log`, `show system logging` | `show cgnat logging`, `monitor cgnat logging` |
| No syslog | APP-NAME `prisma-routing`, facility `daemon` (3) | APP-NAME `prisma-cgnat`, facility `local0` (16) se nada for dito |

O APP-NAME e a facility diferentes deixam um coletor que recebe os dois separá-los num filtro.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Log de eventos: o que entra no registro](/s/wiki/doc/log-de-eventos-o-que-entra-no-registro-bVqxMyHdLa) | Quem escreve, quanto cabe, os níveis, as origens e os tipos de evento |
| [Log de eventos: ler na própria caixa](/s/wiki/doc/log-de-eventos-ler-na-propria-caixa-ERkSwFe0Uu) | `show log` e `monitor log`, com os filtros |
| [Log de eventos: mandar para o syslog do NOC](/s/wiki/doc/log-de-eventos-mandar-para-o-syslog-do-noc-U7sEYKlvaj) | Configurar os destinos, escolher UDP ou TCP, sair pela VRF de gerência e conferir a entrega |
| [Log de eventos: o que chega ao coletor](/s/wiki/doc/log-de-eventos-o-que-chega-ao-coletor-bUZnfRtEYf) | O formato da mensagem, os campos e as outras saídas (API e SNMP) |

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb)
