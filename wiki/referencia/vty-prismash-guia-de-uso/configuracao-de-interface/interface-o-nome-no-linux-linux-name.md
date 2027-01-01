# Interface: o nome no Linux (linux-name)

Esta página explica como o roteamento enxerga cada porta do dataplane e quando você precisa dar a ela outro nome. Na maioria das caixas, não há nada a escrever.


:::info
**Em poucas palavras:** toda interface que tem um bloco `interface` entra no Linux com o próprio nome, sozinha. `linux-name` só serve para dar um nome **diferente**, por exemplo a uma placa cujo nome tem barras.

:::

# Dois mundos e o par que os liga

O dataplane (a parte que encaminha os pacotes) e o sistema operacional são dois mundos, e o roteamento mora no segundo. O que liga os dois é o **par**: a interface pela qual o kernel, o `ip` e o FRR (o programa de roteamento) enxergam a porta do dataplane.

No diagrama, observe que o roteamento nunca fala direto com a porta do dataplane: ele fala com o par.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph dp["Dataplane"]
        D(["<b>enp3s0</b><br/><small>encaminha os pacotes</small>"])
    end
    subgraph lx["Linux"]
        L["Par Linux<br/><small>enp3s0, ou o linux-name</small>"]
        F["Roteamento (FRR)<br/>e o comando ip"]
    end
    D -- "a caixa cria o par<br/>com o mesmo nome" --> L
    L -- "o roteamento enxerga<br/>a porta por aqui" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

**Toda interface entra no Linux com o próprio nome, sozinha.** Assim que uma interface tem um bloco `interface`, com qualquer coisa dentro (até só um `no shutdown`), ela aparece no `ip` e no roteamento com o mesmo nome.

* Isso vale para placa, sub-interface, loopback e placa adicionada com a caixa rodando.
* A `enp3s0` do dataplane é a `enp3s0` do FRR.
* Nada disso aparece na configuração: não há linha a escrever.

# Quando usar `linux-name`

O nome é do Linux, e as regras dele valem: **no máximo 15 caracteres e nenhuma barra**. Uma placa que ninguém nomeou fica com a grafia que o dataplane dá a ela, cheia de barras, e essa o Linux não aceita. Para essa placa, e para quem quer outro nome, existe `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Aqui o roteamento passa a ver a `enp3s0` como `vppwan0`.

A linha só aparece na configuração nesse caso: quando diz um nome **diferente** do da interface.

# O que é recusado

Um nome que o Linux não aceita é recusado, dizendo por quê:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

* **Nome ocupado:** a caixa não toma um nome que o Linux já usa para outra coisa. Pedir o par com um nome ocupado falha, e derrubaria o `commit` inteiro.
* **Nome longo demais para o roteamento:** uma porta com mais de 16 caracteres (o que uma placa sem nome recebe do dataplane) é recusada no `commit`, com o limite na frase, antes de qualquer coisa ser aplicada. Numa caixa instalada isso não acontece: toda placa reivindicada leva o nome que tinha.

# Configuração salva por uma versão anterior

O par é **lido de volta** do equipamento, não lembrado pela VTY. Uma configuração salva por uma versão anterior, que traz `linux-name enp3s0` em `interface enp3s0`, é lida normalmente. O próximo `save` grava o arquivo sem a linha. A caixa continua exatamente igual.

# Como saber se deu certo

`show interface <nome>` mostra o par na linha `linux`. Em `show interface`, a coluna `Linux` traz o par de cada interface.

# Próximo passo

* [Interface: shutdown e no](/s/wiki/doc/interface-shutdown-e-no-lbertlxtpI) — derrubar uma porta e tirar um ajuste
