# Onde vão os registros: coletor, transporte e guarda

Esta página é para quem opera CGNAT e precisa responder a um ofício. Ela explica onde ficam os registros de quem usava cada IP público e porta, como eles saem da caixa e o que acontece quando o coletor sai do ar. Os comandos em detalhe estão em [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq); aqui está o porquê de cada escolha.


:::info
**Em poucas palavras:** a caixa **não guarda** os registros de conexão: ela os exporta, e o seu **coletor** (o servidor que recebe e arquiva os registros) guarda o ano que a lei pede. Para a guarda legal, use um transporte TCP (IPFIX ou syslog). Se o coletor cai, a caixa segura os registros em disco por um tempo e os reenvia na ordem.

:::

# O problema

O Marco Civil da Internet exige que o provedor guarde por um ano os registros de conexão. Com CGNAT, identificar um assinante a partir de *(IP público, porta, instante)* exige o mapeamento que valia naquele instante.

* **Modo determinístico:** o mapeamento é uma fórmula. A configuração em vigor responde, e o que precisa ser guardado é a trilha de configuração.
* **Modo BPA** (blocos entregues sob demanda), e os blocos que um pool determinístico entrega a partir da `reserve`: o bloco é escolhido na hora em que o assinante pede. **O registro exportado é a única prova** de quem segurava uma porta pública.

Esse registro precisa existir em algum lugar por um ano, sobreviver a uma queda do coletor e ser legível sem ajuda de quem o escreveu.

# A ideia: a caixa exporta, o coletor guarda

No volume de log da caixa ficam só a trilha de configuração e o **transbordo** do exportador: os registros que um coletor fora do ar ainda não recebeu.

Observe no desenho o caminho normal (linha cheia) e o desvio para o disco quando o coletor some (linha tracejada).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Na caixa"]
        DP(["<b>Dataplane</b><br/><small>aloca e libera blocos</small>"])
        EX(["<b>Contêiner de log</b><br/><small>no Linux da caixa</small>"])
        SP[("Transbordo em disco<br/><small>volume de log</small>")]
    end
    C[("Coletor<br/><small>guarda um ano</small>")]
    DP -- "eventos de bloco" --> EX
    EX -- "IPFIX por UDP ou TCP,<br/>syslog por TCP" --> C
    DP -. "sem o contêiner,<br/>o dataplane envia" .-> C
    EX -. "coletor fora do ar" .-> SP
    SP -. "volta primeiro<br/>na reconexão" .-> EX
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class DP,EX prisma
    class C ext
```

O registro é por **bloco** de portas, não por fluxo (RFC 8158): um na alocação, um na liberação, um quando as portas se esgotam.

|     | Volume por dia (200 mil assinantes, modo BPA) |
|-----|-----------------------------------------------|
| Registro por bloco (esta caixa) | uns 80 MB                                     |
| NAT que registrasse cada fluxo | cerca de 1,6 GB                               |

Um ano de guarda fica na casa das dezenas de gigabytes, e fica **no disco do coletor**, não da caixa.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Registros: qual transporte escolher](/s/wiki/doc/registros-qual-transporte-escolher-Bh86AE8YjQ) | IPFIX por UDP, IPFIX por TCP ou syslog, e o que cada um pede |
| [Registros: o que o coletor precisa guardar](/s/wiki/doc/registros-o-que-o-coletor-precisa-guardar-EEpafDnBH7) | Além das linhas: template, marcador de reinício, número de empresa, identidade |
| [Registros: quando o coletor some](/s/wiki/doc/registros-quando-o-coletor-some-aNTDdFuxjH) | Fila, transbordo em disco, reenvio na ordem e quando há descarte |
| [Registros: dimensionar o volume de log](/s/wiki/doc/registros-dimensionar-o-volume-de-log-zv1hql3UZo) | Quanto tempo de coletor fora do ar a caixa aguenta |
| [Registros: conferir a exportação](/s/wiki/doc/registros-conferir-a-exportacao-AztTi2lqeG) | Como ler `show cgnat logging` e o teste que prova a guarda |

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq): os comandos, o formato do registro, a identidade do assinante e a trilha de configuração
* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa): por que um modo precisa de exportação e o outro quase não
* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5): o tamanho do volume de log e o espelho em dois discos
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): o disco da caixa e o volume do log
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb): acompanhar a caixa pela NMS
* [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX): o log de eventos da própria caixa (commits, enlaces, logins) é outro fluxo
