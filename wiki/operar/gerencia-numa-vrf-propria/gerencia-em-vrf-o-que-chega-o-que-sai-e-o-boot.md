# Gerência em VRF: o que chega, o que sai e o boot

Esta página explica por onde passa cada tipo de tráfego da própria caixa depois que a gerência vai para a VRF, e o que o boot refaz. Leia antes de pôr um coletor ou um servidor RADIUS atrás da rede de gerência.


:::info
**Em poucas palavras:** o que entra na caixa é respondido pelo mesmo caminho. O que a caixa origina sai pela gerência, a menos que a tabela principal tenha uma rota específica para o destino. A exceção é o IPFIX por UDP, que sai sempre pela tabela principal.

:::

# O que chega

O sshd, a API e o snmpd continuam escutando na tabela principal. Com `system` > `management` > `vrf`, a caixa liga os ajustes do kernel que fazem um serviço da tabela principal:

* atender uma conexão que chega pela VRF;
* escutar no endereço de gerência, mesmo ele estando na VRF;
* manter o IPv6 da placa quando ela troca de tabela.

A resposta segue a conexão. Um serviço que já estava no ar antes do `commit` atende depois dele, sem reinício.

# O que sai

O que a própria caixa origina passa por duas regras, por família (IPv4 e IPv6): primeiro a tabela principal **sem a default dela**, depois a tabela da gerência. Observe no desenho que a default dos assinantes nunca é usada para o tráfego da própria caixa.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    P(["<b>Prisma</b><br/><small>origina um pacote</small>"])
    Q{"A tabela principal<br/>tem rota específica<br/>para o destino?"}
    MAIN["Sai pela<br/>tabela principal"]
    MG["Sai pelas rotas<br/>da gerência"]
    P -- "consulta a principal,<br/>ignorando a default" --> Q
    Q -- "sim" --> MAIN
    Q -- "não" --> MG
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

| Tráfego | Sai por |
|---------|---------|
| SSH, API, prisma-web, consultas SNMP (entrando, IPv4 e IPv6) | a gerência: a resposta segue a conexão |
| traps SNMP | a gerência |
| DNS, NTP, downloads do `system upgrade`, RADIUS | a gerência, a menos que a tabela principal tenha rota específica para o servidor |
| `system logging` (o registro de eventos) | a gerência, a menos que a tabela principal tenha a rota; um destino com `vrf mgmt` vai pela VRF de qualquer jeito |
| syslog e IPFIX por TCP do container de log | a gerência, a menos que a tabela principal tenha rota específica para o coletor; um coletor do lado dos assinantes é alcançado pela rota dele na principal |
| IPFIX por UDP gerado pelo dataplane | **a tabela principal**, sempre |


:::warning
**O IPFIX por UDP não segue a gerência.** O dataplane monta esses pacotes e os manda pela tabela de encaminhamento dele, sem passar pelas regras do Linux. Um coletor que só é alcançável pela rede de gerência precisa de uma rota específica para ele na tabela principal, ou do export por TCP. Sem isso, os registros de tradução não chegam ao coletor.

:::


:::info
**Cuidado com VRF de cliente.** Um serviço que escuta na tabela principal também atende numa VRF de cliente cujo lado Linux alcance o endereço da caixa. Leve isso em conta se uma VRF de cliente tiver rota até a rede de gerência.

:::

# O que sobrevive a um reboot

Com a configuração salva, cada boot põe tudo de volta, nesta ordem:


1. Antes do dataplane, do snmpd, do sshd e da API subirem, a caixa liga os ajustes do kernel e as regras do tráfego dela mesma. Eles nomeiam a tabela 100, não o dispositivo, então não dependem de a VRF já existir.
2. A carga da configuração cria a VRF `mgmt` e põe a placa nela.
3. O caminho de volta da gerência (a default do instalador) vai para a tabela da VRF, nunca para a principal, onde ganharia de novo da default dos assinantes.

Numa placa só do Linux, o boot começa com a placa como o instalador a deixou: endereço e default na tabela principal. A carga da configuração a move para a VRF, com os endereços e as defaults dela. Uma placa só do Linux com `vrf` e nada mais não é tratada como placa faltando: ela é aplicada no boot.

As mesmas regras e ajustes são postos de novo a cada `commit` que muda `system` > `management`. A VRF da placa é lida de volta do Linux: o `show running-config` mostra o `vrf 100`, e o próximo `commit` não mexe na placa.

# Ver também

* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R)
* [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX)
* [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC)
