# Blocos estendidos e a reserva

Esta página explica como dar mais um bloco de portas ao assinante que encheu o dele, e por que um pool determinístico precisa de uma reserva para isso.


:::info
**Em poucas palavras:** com `max-blocks` acima de 1, quem enche ganha outro bloco, até o teto. Num pool dinâmico (BPA) isso funciona direto. Num pool determinístico, só com `reserve`, e ligar a reserva derruba todas as sessões do pool.

:::

# Como a extensão funciona

Com `max-blocks` acima de 1 (o máximo é 255), um assinante com todos os blocos cheios ganha **outro**. De onde sai esse bloco depende do modo do pool:

* num pool **dinâmico** (BPA), de uma lista de blocos livres. Entregar o segundo é a mesma operação que entregar o primeiro;
* num pool **determinístico** (cada assinante tem o bloco calculado por uma fórmula fixa), só de uma **reserva** separada para isso com `reserve`. Sem reserva não existe bloco sobrando, e o assinante que enche é descartado como antes.

```
configure
 nat
  cgnat
   pool residencial
    max-blocks 2
    exit
   exit
  exit
 commit
```

O diagrama mostra o que a caixa decide quando todos os blocos de um assinante enchem. Observe que no pool determinístico tudo depende de haver reserva.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A(["<b>Prisma</b><br/><small>blocos do assinante<br/>todos cheios</small>"])
    B{"Modo do pool?"}
    R{"Tem reserve?"}
    C{"Ainda abaixo<br/>de max-blocks?"}
    E{"Há bloco livre<br/>no pool ou na reserva?"}
    G["Estende<br/><small>registra natEvent 16</small>"]
    D["Descarta<br/><small>natEvent 12</small>"]
    A -- "verifica" --> B
    B -- "dinâmico" --> C
    B -- "determinístico" --> R
    R -- "sim" --> C
    R -- "não: não há bloco sobrando" --> D
    C -- "sim" --> E
    C -- "não: o teto é o teto" --> D
    E -- "sim" --> G
    E -- "não" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A prisma
```

O **teto** importa tanto quanto a extensão. Sem ele, um host infectado consome o pool de que todos os outros assinantes precisam, e você troca uma reclamação de cliente por uma parada.

## O registro da extensão

Toda extensão é registrada como `natEvent 16`, e sua liberação como `natEvent 17`. Uma extensão não pode ser deduzida de nada, nem da fórmula nem do primeiro bloco. Por isso, um bloco que o log não registra não pode ser atribuído a ninguém.

# A reserva de um pool determinístico

Num pool determinístico, a fórmula atribui **todos** os blocos a alguém. Um bloco entregue como extensão sem reserva seria um bloco que a fórmula dá a outra pessoa. Entregá-lo quebraria o mapeamento dela, sem erro em lugar nenhum.

`reserve <n>` resolve isso: ele tira `n` blocos de **cada** endereço público da fórmula e os guarda para extensões.


:::warning
**Ligar ou mudar a reserva é mudança de capacidade.** A fórmula passa a ter menos blocos por endereço, o pool é reconstruído e **todas as sessões dele caem**. Por isso o `commit` comum recusa, e é preciso pedir pelo nome com `commit remap`. Faça numa janela de manutenção.

:::


1. Confira o impacto antes. Quantos assinantes perdem o bloco ou mudam de lugar depende da política do pool, e `commit check` diz a conta exata.
2. Configure a reserva e o teto, e confirme com `commit remap`:

   ```
   configure
    nat
     cgnat
      pool residencial
       reserve 1
       max-blocks 2
       exit
      exit
     exit
    commit remap
   ```
3. Confira a conta em `show cgnat pool`: quantos blocos por endereço a fórmula ainda usa e quantos ficaram guardados.


:::info
**O bloco da reserva não sai da fórmula, então precisa ir para o log.** Num pool determinístico com reserva, cada bloco de extensão é exportado como `natEvent 16` e liberado como `natEvent 17`, exatamente como num pool dinâmico. É a única coisa que um pool determinístico registra por assinante. Um pool com reserva e **sem exportação** configurada recebe um aviso no `commit check` e no `commit`: sem o registro, ninguém consegue dizer de quem era uma porta daquela reserva.

:::

## Reserva pequena e reserva esgotada

* Uma reserva **menor que o número de workers** do dataplane é aceita, com aviso. Os workers que ficaram sem bloco reservado não conseguem estender os assinantes deles.
* A **reserva esgotada** é contada à parte em `show cgnat blocks`, separada do assinante que bateu no `max-blocks`. A primeira pede reserva maior; a segunda, teto maior.

# Como saber se deu certo

* `show cgnat pool` mostra os blocos guardados na reserva.
* `show cgnat subscriber <ip>` mostra o bloco de extensão marcado como tal, para quem encheu o primeiro.
* O coletor de logs recebe `natEvent 16` a cada extensão.

# Próximo passo

[Começar pequeno e crescer só quem precisa](/s/wiki/doc/comecar-pequeno-e-crescer-so-quem-precisa-zGuyvixufZ)
