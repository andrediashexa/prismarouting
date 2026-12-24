# Pool: prefix-list, faixa de portas e reserva

Os lados dados por prefix-list, a faixa de portas de um assinante, o bloco de reserva e onde ficam os blocos extras. Esta página faz parte de [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

# Lados dados por prefix-list

Um lado do pool pode vir de uma `ip prefix-list` em vez de prefixos digitados: a mesma lista do roteamento, com `seq`, `permit`/`deny`, `ge`/`le` e uma descrição por entrada.

| Comando | Argumento | O que define |
|---------|-----------|--------------|
| `prefix-list-inside <lista>` | `<prefix-list>` | os assinantes: origem que casa um `permit` é traduzida; origem que casa um `deny` **sai sem NAT**, com o próprio endereço; origem que não casa nada não é deste pool |
| `prefix-list-outside <lista>` | `<prefix-list>` | os endereços públicos: os `permit` **menos** os `deny` |

Cada lado é **um ou outro**: `prefix-inside` ou `prefix-list-inside`, `prefix-outside` ou `prefix-list-outside`. O `commit` recusa um pool com os dois no mesmo lado e diz qual pool e qual lado.

```
prisma# [edit] ip prefix-list CGN-IN seq 5 deny 100.64.1.0/24 description "faixa de gerência"
prisma# [edit] ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
prisma# [edit] ip prefix-list CGN-OUT seq 5 deny 203.0.113.129/32
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/28
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-list-inside CGN-IN
prisma# [edit nat / cgnat / pool residencial] prefix-list-outside CGN-OUT
```

Com isso o pool traduz `100.64.0.0/24` e `100.64.2.0/23`, deixa `100.64.1.0/24` passar sem tradução, e usa os quinze endereços de `203.0.113.128/28` que sobram tirando o `.129`.

**Como uma lista vira um conjunto de endereços.** No roteamento, uma entrada casa uma **rota** pelo tamanho: `permit 203.0.113.128/28` casa só a rota `/28`. Um pool lê a mesma lista como **endereços**, e por isso a regra aqui é outra:

* uma entrada sem `ge` nem `le` cobre **todos** os endereços do prefixo;
* com `ge` ou `le`, cada endereço conta como um `/32`, e a entrada cobre o prefixo quando 32 está na janela - `le 32` ou um `ge` sozinho cobrem tudo;
* uma entrada cuja janela deixa o `/32` de fora (`le 24`, por exemplo) não casa endereço nenhum, e o `commit` recusa o pool que usa a lista, nomeando a entrada.

Vale a primeira entrada que casar, na ordem do `seq`, como no roteamento. Onde a mesma lista é usada por um vizinho BGP ou por uma route-map, ela continua valendo pela regra de rotas: só o pool a lê como endereços.

**O que o** `**commit**` **recusa:** uma lista que não existe ou que não tem entrada; uma entrada que não casa endereço nenhum; uma `prefix-list-inside` que não traduz ninguém; um `deny` na `prefix-list-outside` que deixa o pool **sem endereço público**; um `deny` de origem que outro pool traduz (a origem é de um pool ou sai sem tradução, não as duas coisas); e uma lista que se desdobra em mais de 255 prefixos, o máximo que o dataplane recebe numa mensagem. Um pool NAT64 não aceita prefix-list.

**Mudar a lista reaplica o pool.** O conjunto que a lista dá é o mapeamento: se ele muda, o pool é reconstruído no `commit`, como se o prefixo tivesse sido digitado de novo - e, num pool determinístico, isso remapeia assinantes. O `show configuration compare` mostra a linha da lista que mudou e, embaixo do pool, o que ele passa a traduzir, em linhas `!`:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Só o nome da lista e o que ela deixa de fora (as origens sem tradução, os públicos excluídos) mudam **no lugar**; trocar a lista por outra que dá os mesmos endereços não derruba ninguém.

**Mover entradas, como no Junos.** `ip prefix-list <lista> insert seq <n> before|after seq <m>` move a entrada `n` para antes ou depois da `m`; se não há número livre entre as duas, a lista inteira é renumerada de 10 em 10 na nova ordem, e a caixa avisa. `ip prefix-list <lista> resequence` renumera de 10 em 10. A descrição de cada entrada vai junto.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**A descrição por entrada** é guardada pela própria caixa - o roteamento só tem descrição para a lista inteira - e aparece no `show configuration` no fim da linha da entrada. Uma entrada com descrição precisa de `seq`; digitada sem, a caixa dá a ela o `seq` que o roteamento daria.

**O que o pool usa de fato:** `show cgnat pool <nome>` mostra as linhas do dataplane para o pool e, embaixo, cada lado com a sua origem (`prefix-list CGN-IN` ou `typed`), o que ele traduz (`translated`, `public`) e o que as listas deixaram de fora (`untranslated`, `excluded`). A trilha datada (`show cgnat history`) registra os mesmos conjuntos e os nomes das listas, para que um mapeamento determinístico possa ser recalculado sabendo quais endereços ficaram fora.

```
prisma> show cgnat pool <nome>
```

## As duas pontas de `ports` são conferidas na hora, e a faixa no `commit`

Uma porta é um número de 16 bits dos dois lados: se `ports 70000 80000` fosse aceito, o que chegaria ao dataplane seria `4464-14464`, e a partir daí nenhuma recusa conseguiria nomear os 70000 - o número já não existiria. Então cada ponta é recusada onde você a digita, e a recusa diz **qual das duas**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Algo que não é número responde por extenso, porque a ação é outra - não é escolher outro valor, é escrever um número:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Duas portas legítimas na ordem errada são uma recusa diferente, e de propósito: a faixa não é o que está errado ali.

```
error: invalid argument: ports 9000 100: the max is below the min
```

A terceira coisa que pode estar errada só aparece no `commit`, e não na linha: uma faixa estreita demais para caber **um bloco**. Ela depende do `block-size`, que você pode digitar depois do `ports` - conferir na linha recusaria uma ordem de edição legítima. Então a pergunta é feita uma vez, do pool pronto:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

As duas sentenças saem inteiras, cada uma na sua linha, pelo mesmo motivo de sempre: é uma delas que você vai editar, e as duas carregam números que você vai comparar.

# A faixa de portas que um assinante pode chegar a ter

`block-size` e `max-blocks` juntos **já são uma faixa**, e é assim que um pool atende um medidor inteligente e uma casa pesada ao mesmo tempo:

```
block-size 64
max-blocks 8
```

Um assinante **começa com 64 portas**. Só recebe um segundo bloco quando enche o primeiro, e só então um terceiro - até 8 blocos, 512 portas. O medidor nunca pede o segundo e custa 64 portas ao pool; a casa pesada chega às 512 sozinha, sem ninguém configurar nada para ela.

`show cgnat pool` mostra a faixa em portas, que é a unidade em que se vende:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

## Uma primeira alocação maior que o degrau

Num pool `mode bpa`, a primeira alocação pode ser maior que o degrau em que o assinante cresce. Para começar com 512 portas e crescer de 256 em 256, até 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```

O bloco é de 256 portas, e é esse o degrau. `initial-allocation 512` faz o assinante novo receber **dois** blocos já no primeiro pacote. Dali em diante ele ganha um bloco de 256 cada vez que enche os que tem, até os 10 blocos do `max-blocks`. `show cgnat pool` mostra a faixa a partir da primeira alocação:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

O `commit` recusa três coisas, porque em nenhuma delas o número faria o que diz:

* **portas que não fecham um número inteiro de blocos** (`initial-allocation 300` com `block-size 256`);
* **mais do que o** `**max-blocks**` **permite** (`initial-allocation 4096` com 10 blocos de 256);
* **um pool** `**mode deterministic**`, em que o primeiro bloco do assinante é o da fórmula.

Cada bloco da primeira alocação vira um registro próprio no log de blocos, exatamente como se tivesse sido entregue um de cada vez. Mudar `initial-allocation` vale para os **próximos** assinantes novos e não mexe em quem já tem blocos, por isso é aplicado no lugar, sem derrubar sessão.

Um assinante que fica sem sessão nenhuma e volta antes de o bloco dele ser liberado recebe de volta o mesmo primeiro bloco, e cresce dali pelos degraus normais. A primeira alocação completa é para quem chega sem bloco nenhum.

O preço de um bloco pequeno é o **volume de registro**: cada bloco entregue a um assinante vira um registro próprio no log de blocos. Uma casa que chega a 8 blocos gera 8 registros; com `block-size 512` e um bloco só, gera 1. Escolha o menor bloco que ainda deixe a maioria dos assinantes dentro de **um** bloco, e use `max-blocks` para a minoria que precisa de mais.

# O bloco de reserva de um pool determinístico

Num pool `mode deterministic` **não existe bloco sobrando**: a fórmula entrega todos os blocos a algum assinante. Quem enche o seu bloco é derrubado - a internet do cliente para com a caixa saudável - porque qualquer bloco entregue como extra seria o bloco de outra pessoa, e o mapeamento dela quebraria em silêncio.

`reserve <n>` guarda **n blocos de cada endereço público** fora da fórmula. São esses, e só esses, os blocos que um pool determinístico tem para dar.

```
reserve 1
```

A conta muda junto, e é o preço:

```
blocos por endereço      = portas por endereço / block-size
blocos que a fórmula usa = blocos por endereço - reserve
capacidade               = endereços públicos x blocos que a fórmula usa
```

`show cgnat pool` mostra as duas contas lado a lado, e a capacidade já vem descontada:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

Cada bloco entregue da reserva vira **um registro próprio** no log de blocos, e a devolução dele também. É a única coisa que o modo determinístico registra por assinante, e tem de ser: é o único bloco que a fórmula não produz, então a configuração datada não responde por ele sozinha.

`show cgnat blocks` mostra a reserva e conta as recusas:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

Essa contagem é **separada** de um assinante bater no `max-blocks`, porque a ação é outra: contra uma, aumentar a reserva ou acrescentar endereços públicos; contra a outra, aumentar o limite por assinante.

Três coisas que vale saber antes de escolher o número:

* **Uma reserva menor que o número de workers deixa workers sem nada.** A caixa avisa na criação do pool e cria o pool assim mesmo - recusar faria um pool aceito hoje não subir depois de a máquina ganhar workers, o que derruba todo mundo.
* **A caixa prefere um bloco do próprio endereço público do assinante**, para que quem está do outro lado continue vendo um host só. É preferência, não garantia: se não houver um livre na fatia daquele worker, ela entrega outro em vez de recusar.
* `**reserve**` **não vale em** `**mode bpa**` e é recusado lá. Um pool dinâmico já tem blocos sobrando - a lista de livres é exatamente de onde sai o bloco extra - então uma reserva tiraria blocos da própria lista de onde eles vêm.

# Onde ficam os blocos extras de um assinante

`block-stride <n>` decide a distância entre os blocos que um mesmo assinante segura. Vale só em `mode bpa`: num pool determinístico o bloco extra vem da reserva, que é um conjunto à parte, e a distância não se aplica a ele - e o `commit` recusa a combinação, em vez de guardar um ajuste que nunca teria efeito; a frase está em [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).

| Valor | O que acontece |
|-------|----------------|
| `0` (padrão) | o bloco extra vai para onde o pool tiver um livre - comportamento de sempre |
| `1`   | os blocos ficam **colados**: o segundo começa onde o primeiro termina |
| `n`   | os blocos ficam `n × block-size` portas afastados, no mesmo endereço público |

**Colado (**`**1**`**)** deixa o assinante com uma faixa contínua de portas. É a opção para quem atende ofício e investigação: uma faixa em vez de várias, e o técnico que olha um horário não precisa cruzar três intervalos separados.

**Afastado (**`**n**` **maior)** espalha o assinante pela faixa de portas do próprio endereço público. É a opção para quem quer que observar um intervalo de portas de fora diga o mínimo possível sobre um cliente.

Nenhuma das duas é obviamente certa - por isso é um ajuste, e por isso o padrão é o comportamento antigo: uma configuração escrita antes de o `stride` existir se comporta igual quando a caixa passa a rodar uma versão nova.


:::info
**O** `**stride**` **nunca custa tráfego a um cliente.** Se o bloco que a distância aponta já estiver com outro assinante, ou se o assinante estiver no fim da faixa de portas do seu endereço público, a caixa entrega **outro bloco qualquer** em vez de recusar. O cliente continua funcionando; o que muda é só onde o bloco caiu.

:::

`show cgnat blocks` conta os dois casos, e é onde se confere se o ajuste está valendo de fato:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Só zeros na primeira coluna com números na segunda quer dizer que a distância escolhida **não cabe** nesta caixa. Isso acontece quando a máquina roda com vários workers: os blocos são divididos entre eles, e um assinante só pode receber blocos da fatia do seu próprio worker. A caixa avisa no momento em que o pool é criado e diz qual distância serve:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

São **três** linhas, e o dataplane as escreve inteiras: a primeira passa de 170 colunas e a última de 100, então num console de 80 o terminal é que dobra. Quem procurar a frase inteira na tela procura o começo dela, não uma linha que termina onde a sua janela termina.

É um aviso e não uma recusa de propósito: o número de workers é ajuste de inicialização, e uma configuração recusada por causa dele deixaria o pool **sem subir** depois de um reinício - o que derruba todo mundo, para atender a uma preferência de arrumação.

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a página que reúne este assunto
