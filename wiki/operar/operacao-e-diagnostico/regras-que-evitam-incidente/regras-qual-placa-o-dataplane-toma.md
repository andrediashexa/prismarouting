# Regras: qual placa o dataplane toma

Esta página explica quais placas de rede a caixa entrega ao dataplane, qual fica com o Linux, e como escolher à mão. Errar aqui é o jeito mais comum de uma caixa sair da rede.


:::info
**Em poucas palavras:** a caixa toma todas as placas, menos uma reservada ao Linux (a de gerência informada na instalação), e nunca a última. Para escolher à mão, use `system` > `dataplane` > `interface`. A troca só vale no próximo boot ou com `system dataplane restart`.

:::

# O que acontece com a placa tomada

O **DPDK** (a biblioteca que deixa o dataplane falar direto com a placa) tira a placa do Linux. A placa que o dataplane toma deixa de existir para o sistema. O que chegava à caixa por ela passa a chegar pelo **par** que o dataplane mantém do lado do Linux, chamado `linux_cp`.

Observe no desenho, numa caixa de uma placa só, como a gerência continua chegando ao Linux pelo par.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V["Você, por SSH"]
    subgraph caixa["Caixa de uma placa só"]
        D(["<b>Dataplane</b><br/><small>tomou a placa enp1s0</small>"])
        P["Par linux_cp enp1s0<br/><small>mesmo endereço, MAC<br/>e gateway</small>"]
        L["Linux da caixa<br/><small>SSH, API, SNMP</small>"]
    end
    V -- "chega pela placa" --> D
    D -- "passa o tráfego<br/>de gerência ao par" --> P
    P -- "entrega ao Linux,<br/>que responde" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

# A regra automática

Sem ninguém configurar nada:

* A caixa toma **todas** as placas de rede que tem, menos **uma reservada ao Linux**: a da rede de gerência que foi informada na instalação.
* Quem respondeu `none` ali, que é o padrão do instalador, não reservou nenhuma.
* A reserva nunca fica com a última placa. Numa caixa de uma placa só, essa placa vai para o dataplane, e o endereço de gerência vai junto com ela para o par do lado do Linux, com o mesmo MAC e o mesmo gateway.

O caminho de volta (endereço, MAC e gateway) é lido **da própria placa, no boot que a toma**, antes de ela sair do Linux.

* Uma placa cujo caminho de volta não pode ser lido **não é tomada**.
* Se o dataplane não consegue subir, a caixa devolve as placas ao driver do kernel sozinha.

`show hardware` diz quais placas a caixa tomou, qual carrega a rota padrão, e por quê.

# Escolher a placa à mão

Numa máquina com várias placas, em que só uma carrega assinantes, diga qual em `system` > `dataplane`:

```
configure
system
dataplane
interface enp2s0
commit
```

* A placa nomeada é tomada **qualquer que seja a rota que ela carrega**, e passa a ser a única.
* Não há mais recusa no prompt por ser a placa por onde você está conectado: a caixa nova é configurada no console, e é ali que essa decisão é tomada.
* `no interface`, no mesmo lugar, devolve a escolha à caixa (a regra automática acima).


:::warning
**O** `**commit**` **guarda a escolha e não reinicia o dataplane.** A placa troca de dono no próximo boot, ou com `system dataplane restart`. Os dois derrubam o encaminhamento por alguns segundos e jogam fora o bloco de portas de todos os assinantes. O próprio `commit` diz se a placa escolhida é a que carrega a sua sessão. Escolha a janela.

:::

# Como saber se deu certo

Depois do reinício, `show hardware` diz que o dataplane tem a placa escolhida, e as outras aparecem com o Linux.

# Próximo passo

[Regras: recuperar uma caixa que ficou inalcançável](/s/wiki/doc/regras-recuperar-uma-caixa-que-ficou-inalcancavel-Ryz5nmjgtk)
