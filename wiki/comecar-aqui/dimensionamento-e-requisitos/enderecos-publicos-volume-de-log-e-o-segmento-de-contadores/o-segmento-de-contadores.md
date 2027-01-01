# O segmento de contadores

Esta página explica o segmento de contadores do dataplane, que derruba o encaminhamento inteiro quando enche. Uma caixa de CGNAT comum não chega perto do limite. Leia se você cria **uma interface por cliente**.


:::info
**Em poucas palavras:** a caixa dimensiona o segmento sozinha no boot, a partir da configuração. O self-test diz quanto dele está gasto. Só mude o tamanho à mão se a sua topologia cria interfaces com a caixa rodando.

:::

# O que é e quando enche

O dataplane publica todos os contadores dele num segmento de memória de tamanho **fixo**. Cada interface que ele carrega ocupa uma parte desse segmento: cerca de 2,4 kB, mais 200 bytes por thread do dataplane. O segmento não cresce.


:::warning
Quando o segmento enche, o dataplane **não recusa a interface seguinte: ele aborta**. A caixa perde o encaminhamento inteiro, de uma vez, e não escreve nenhuma explicação antes de cair.

:::

O tamanho de fábrica é o do próprio dataplane: **32 MB**. Quanto cabe nele depende do número de threads, porque cada thread soma contadores a cada interface. Medido com subinterfaces VLAN:

| Threads do dataplane | Abortou depois de |
|---------------------:|------------------:|
| 1                    | 7\.800 interfaces |
| 3                    | 5\.100 interfaces |
| 8 (uma máquina de oito núcleos) | 3\.300 interfaces |

Com o segmento em 1 GB, uma caixa chegou a 40.000 interfaces. Foi ali que a medição parou, não onde ela encontrou um limite.

**Assinante não é interface.** 200 mil assinantes atrás de um pool dividem um punhado de portas. Quem chega perto do limite é quem cria uma interface por cliente: uma subinterface QinQ por assinante, por exemplo, ou uma sessão PPPoE, que também é uma interface.

# Como a caixa dimensiona sozinha

No boot, a caixa conta:

* as interfaces que o arquivo de configuração nomeia;
* o lado Linux de cada par que o dataplane mantém com o Linux;
* o máximo de sessões PPPoE que a configuração permite.

Para cada uma, ela reserva **três vezes o que os contadores dela pesam** nas threads que a caixa vai rodar: uns 7,9 kB numa thread, 12,1 kB em oito. Três vezes porque crescer a tabela de contadores exige a cópia velha e a nova ao mesmo tempo, e o aborto medido chegou a 2,5 vezes o peso.

* Se essas interfaces couberem nos 32 MB de fábrica, ela **não escreve nada**. Reservar menos do que o dataplane já dá de graça só tiraria contadores da sua caixa.
* Ela nunca dá ao segmento mais de um quarto da memória que o plano de controle mantém. Uma configuração que pediria mais recebe esse teto, e o ajuste de boot diz quantas interfaces ele comporta.

O que nenhum arquivo de configuração tem é a interface criada **enquanto a caixa roda** (fora as sessões PPPoE, cujo máximo a configuração declara). Se a sua topologia cria interface em tempo de execução, o número é seu: veja a seção abaixo.


:::warning
**O tamanho novo só vale no próximo start do dataplane.** O segmento é lido quando ele sobe e nunca cresce depois. Se você criar milhares de subinterfaces numa caixa que já está ligada, elas gastam o segmento com que aquela caixa subiu. O cálculo entra no arquivo de configuração do dataplane no boot seguinte, e vale a partir dali.

:::

# O que o self-test diz

O self-test de boot imprime quanto do segmento está gasto, sobre quantas interfaces, e **quem escolheu o tamanho**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

A última linha tem três respostas possíveis:

| Linha | Quem escolheu |
|-------|---------------|
| `VPP's own default, which this product does not set` | O padrão do dataplane |
| `chosen by prisma-routing-tune from this box's configuration` | A caixa calculou |
| `set in /etc/prisma-routing/vpp-base.conf` | Você          |

Passando da metade, isso vira um aviso. Passando de três quartos, vira uma **falha**, com o que acontece quando enche e com o que fazer a respeito. Três quartos, e não noventa por cento, porque o último pedaço não é aproveitável: a tabela de contadores é um bloco só de memória, e crescer significa copiá-la inteira.

# Como escolher o tamanho você mesmo


1. Edite `/etc/prisma-routing/vpp-base.conf`, o arquivo base do dataplane:

   ```
   statseg {
     size 256M
   }
   ```
2. Reinicie a caixa.

O ajuste automático de boot **nunca sobrescreve** esse trecho. Ele acrescenta os blocos que calcula **depois** do que está nesse arquivo. Quando existe um `statseg` seu, ele não escreve nenhum: o número passa a ser inteiramente seu, inclusive se for menor do que a conta dele pediria.


:::warning
**Esse segmento é RAM que sai do resto.** Não peça 1 GB numa caixa de 6 GB por precaução. Peça o que o número de interfaces da sua topologia pede, e confira no self-test do boot seguinte quanto disso está realmente sendo usado.

:::

# Como saber se deu certo

No boot seguinte, o self-test mostra `[ ok ] statistics segment`, com o gasto abaixo da metade e `size: set in /etc/prisma-routing/vpp-base.conf`.

# Ver também

* Volte para [Endereços públicos, volume de log e o segmento de contadores](/s/wiki/doc/enderecos-publicos-volume-de-log-e-o-segmento-de-contadores-bfMwFydPbR)
