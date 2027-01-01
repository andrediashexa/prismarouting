# Serviços e ordem de boot

Esta página mostra os serviços da caixa, a ordem em que sobem e como ver cada um. Ela faz parte de [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt).


:::info
**Em poucas palavras:** desde a 0.117.0, o dataplane (a parte que encaminha os pacotes) e o roteamento rodam em **containers**, ambientes isolados dentro do Linux da caixa. No boot, primeiro vem o ajuste da máquina, depois os containers, depois a configuração salva, e por fim o autoteste no console.

:::

# Containers no lugar das units antigas

A caixa instalada habilita `prisma-routing-containers.service` e desabilita `vpp.service` e `frr.service`. Os três não podem rodar juntos, porque disputam os mesmos sockets, as mesmas hugepages e a mesma placa.

# A ordem de boot

Observe no desenho quem precisa estar pronto antes de quem, e o vigia que age só quando o dataplane desiste.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    T["prisma-routing-tune<br/><small>isolcpus, hugepages,<br/>bind da placa</small>"]
    C(["<b>prisma-routing-containers</b><br/><small>vpp + frr em containers</small>"])
    H["prisma-routing.service<br/><small>aplica a config salva</small>"]
    S["prisma-routing-selftest<br/><small>relatório no console</small>"]
    W["card-watch.timer<br/><small>a cada 5 s</small>"]
    T -- "ajusta a máquina antes" --> C
    C -- "o dataplane já<br/>aceita comandos" --> H
    H -- "depois confere<br/>e relata" --> S
    W -. "se o dataplane desistir,<br/>anota o motivo e<br/>devolve a placa" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class C prisma
```

# Os serviços

| Serviço | Função |
|---------|--------|
| `prisma-routing-tune` | ajuste de boot (isolcpus, hugepages). Roda em **todo** boot, sem sentinela, e de novo em cada `system dataplane restart` |
| `prisma-routing-containers` | sobe como containers o dataplane, o roteamento, o plano de gerência (a VTY), o exportador dos registros de CGNAT e, com PPPoE configurado, o plano de controle do PPPoE |
| `prisma-routing-doors` | executa no host o que a VTY pede (contas, sshd, SNMP, reboot), só nas formas que conhece; cada pedido vira uma linha no journal. Mudanças são de root; atualização, reboot, desligamento e reinício do dataplane também de quem tem `operator`; perguntas que só leem, de qualquer conta |
| `prisma-routing-card-watch.timer` | a cada 5 segundos: devolve a configuração a um dataplane que o Docker subiu de novo depois de uma queda, e percebe um dataplane que o Docker desistiu de reiniciar, anota o motivo e devolve a placa ao kernel |
| `prisma-routing-backplane` | a rede interna própria dos containers, numa VRF separada, que não vaza para a tabela principal |
| `prisma-routing.service` | aplica a configuração salva (`prismash --load`) |
| `prisma-routing-selftest` | verifica e reporta no console |

O ajuste roda em todo boot justamente para que uma mudança em `tune.env` ou uma troca de NIC seja honrada.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Serviços: os containers e a VTY](/s/wiki/doc/servicos-os-containers-e-a-vty-wDz8qpmA9W) | Quais containers devem estar de pé, onde roda a VTY e o que a unit faz antes de subi-los |
| [Serviços: quando o dataplane desiste ou demora](/s/wiki/doc/servicos-quando-o-dataplane-desiste-ou-demora-AL2iWCiH7K) | O vigia de placa, o arquivo do motivo e a espera de até 60 s no boot |
| [Serviços: voltar para as units sem containers](/s/wiki/doc/servicos-voltar-para-as-units-sem-containers-oQJ7WBajQC) | Os dois comandos que tiram os containers |
| [Autoteste: as filas de recepção](/s/wiki/doc/autoteste-as-filas-de-recepcao-Ul3h3v8zqa) | A linha `rx queues`: quantas filas a placa abriu de verdade |
| [Autoteste: o ajuste de boot está valendo?](/s/wiki/doc/autoteste-o-ajuste-de-boot-esta-valendo-Q1AX5w3Ro2) | As respostas do autoteste para cada regra de ajuste do kernel |

# Como saber se deu certo

```
docker ps --format "{{.Names}} {{.Status}}"
```

Numa caixa saudável, todos aparecem `Up`:

| Container | O que é |
|-----------|---------|
| `prisma-routing_vpp_1` | o dataplane |
| `prisma-routing_frr_1` | o roteamento |
| `prisma-routing_mgmt_1` | a VTY   |
| `prisma-routing_logger_1` | o exportador dos registros de CGNAT por TCP, syslog e UDP |
| `prisma-routing_bng_1` | só com PPPoE configurado |

Sem o `logger`, a caixa continua registrando: o próprio dataplane volta a enviar os registros, e `show cgnat logging` diz quem está enviando.

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): a página que reúne este assunto
