# CGNAT: habilitar na interface e como a caixa grava

Esta página mostra como dizer à caixa por qual porta chegam os assinantes e por qual sai o tráfego traduzido. Mostra também como o bloco de CGNAT aparece quando você lê a configuração.


:::info
**Em poucas palavras:** o lado do CGNAT é uma propriedade da interface. Você escreve `cgnat inside` na porta dos assinantes e `cgnat outside` na porta de saída, dentro do bloco de cada interface.

:::

# Os dois lados

Observe no desenho que o tráfego entra pela porta `inside` com endereço privado e sai pela porta `outside` já com endereço público.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        A["Assinantes<br/><small>100.64.0.0/22</small>"]
    end
    subgraph caixa["Caixa Prisma"]
        I["enp1s0<br/><small>cgnat inside</small>"]
        P(["<b>CGNAT</b><br/><small>pool residencial</small>"])
        O["enp2s0<br/><small>cgnat outside</small>"]
    end
    subgraph inet["Internet"]
        S["Sites"]
    end
    A -- "chegam com endereço privado" --> I
    I -- "entra no pool" --> P
    P -- "sai com endereço público" --> O
    O -- "203.0.113.0/28" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

* `inside` é a porta por onde os assinantes chegam.
* `outside` é a porta por onde o tráfego traduzido sai.

# Exemplo completo

```
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```


1. `interface enp1s0` entra no bloco da porta dos assinantes; `cgnat inside` marca o lado interno.
2. `interface enp2s0` entra no bloco da porta de saída; `cgnat outside` marca o lado externo.
3. Aplique com `commit` (de qualquer nível).

| Comando (no bloco da interface) | O que faz |
|---------------------------------|-----------|
| `cgnat inside`                  | os assinantes chegam por esta porta |
| `cgnat outside`                 | o tráfego traduzido sai por esta porta |
| `no cgnat`                      | tira a interface do CGNAT |

# A forma antiga continua aceita

A forma antiga, `interface enp1s0 inside` dentro de `nat` / `cgnat`, continua aceita, para que roteiros e scripts já escritos sigam funcionando. A caixa avisa onde a linha passa a aparecer:

```
prisma# [edit nat / cgnat] interface enp1s0 inside
  note: kept as 'cgnat inside' in the block of interface enp1s0
```

Um arquivo salvo por uma versão anterior, com as linhas dentro de `cgnat`, é lido normalmente. O próximo `save` grava cada uma no bloco da sua interface.


:::info
**A placa que vai para o dataplane não se escolhe aqui.** Ela é nomeada em `system` > `dataplane` > `interface <placa>`, e `show hardware` marca qual delas carrega a rota padrão — o caminho por onde a caixa é gerenciada. Nomear essa placa é aceito, e o `commit` diz se a entrega derruba a sessão em que você está. Numa caixa de uma placa só, o endereço de gerência vai junto para o par que o dataplane mantém. O passo a passo está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

# Como a caixa grava

`show running-config`, `show configuration` e o arquivo que o `save` grava trazem o bloco inteiro, do jeito que se digita:

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
! interfaces
interface enp1s0
 cgnat inside
 exit
interface enp2s0
 cgnat outside
 exit
```

* Dentro de `nat` / `cgnat` ficam os pools e, depois deles, os ajustes globais.
* O lado de cada interface aparece no bloco dela, junto com o endereço, a descrição e o MTU. Quem lê uma porta vê ali mesmo que os assinantes chegam por ela.

# Como saber se deu certo

Rode `show running-config` e confira que `cgnat inside` aparece no bloco da porta dos assinantes e `cgnat outside` no da porta de saída.

# Próximo passo

* [CGNAT: exportar o registro (IPFIX e syslog)](/s/wiki/doc/cgnat-exportar-o-registro-ipfix-e-syslog-MgSgVHc1E0)
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — a visão geral
