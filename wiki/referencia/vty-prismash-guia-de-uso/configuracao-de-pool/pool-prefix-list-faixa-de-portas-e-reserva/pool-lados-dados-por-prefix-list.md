# Pool: lados dados por prefix-list

Esta página mostra como um lado do pool pode vir de uma `ip prefix-list` em vez de prefixos digitados. Serve para quem quer tirar faixas do pool (a gerência, um endereço público reservado) sem quebrar o prefixo em pedaços.


:::info
**Em poucas palavras:** use `prefix-list-inside` e `prefix-list-outside`. No lado de dentro, `permit` é traduzido e `deny` sai **sem NAT**. No lado de fora, os endereços públicos são os `permit` menos os `deny`. Mudar a lista pode reconstruir o pool.

:::

Uma **prefix-list** é a mesma lista do roteamento, com `seq` (o número da entrada), `permit`/`deny`, `ge`/`le` e uma descrição por entrada.

# Exemplo completo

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

Com isso o pool:

* traduz `100.64.0.0/24` e `100.64.2.0/23`;
* deixa `100.64.1.0/24` passar sem tradução;
* usa os quinze endereços de `203.0.113.128/28` que sobram tirando o `.129`.

# Os comandos

| Comando | Argumento | O que define |
|---------|-----------|--------------|
| `prefix-list-inside <lista>` | `<prefix-list>` | os assinantes: origem que casa um `permit` é traduzida; origem que casa um `deny` **sai sem NAT**, com o próprio endereço; origem que não casa nada não é deste pool |
| `prefix-list-outside <lista>` | `<prefix-list>` | os endereços públicos: os `permit` **menos** os `deny` |

Cada lado é **um ou outro**: `prefix-inside` ou `prefix-list-inside`, `prefix-outside` ou `prefix-list-outside`. O `commit` recusa um pool com os dois no mesmo lado e diz qual pool e qual lado. Um pool NAT64 não aceita prefix-list.

# Como uma lista vira um conjunto de endereços

No roteamento, uma entrada casa uma **rota** pelo tamanho: `permit 203.0.113.128/28` casa só a rota `/28`. Um pool lê a mesma lista como **endereços**, e por isso a regra aqui é outra:

* uma entrada sem `ge` nem `le` cobre **todos** os endereços do prefixo;
* com `ge` ou `le`, cada endereço conta como um `/32`, e a entrada cobre o prefixo quando 32 está na janela — `le 32` ou um `ge` sozinho cobrem tudo;
* uma entrada cuja janela deixa o `/32` de fora (`le 24`, por exemplo) não casa endereço nenhum, e o `commit` recusa o pool que usa a lista, nomeando a entrada.

Vale a primeira entrada que casar, na ordem do `seq`, como no roteamento. Onde a mesma lista é usada por um vizinho BGP ou por uma route-map, ela continua valendo pela regra de rotas: só o pool a lê como endereços.

# O que o `commit` recusa

* uma lista que não existe ou que não tem entrada;
* uma entrada que não casa endereço nenhum;
* uma `prefix-list-inside` que não traduz ninguém;
* um `deny` na `prefix-list-outside` que deixa o pool **sem endereço público**;
* um `deny` de origem que outro pool traduz (a origem é de um pool ou sai sem tradução, não as duas coisas);
* uma lista que se desdobra em mais de 255 prefixos, o máximo que o dataplane recebe numa mensagem.

# Mudar a lista reaplica o pool

O conjunto que a lista dá é o mapeamento. Se ele muda, o pool é reconstruído no `commit`, como se o prefixo tivesse sido digitado de novo — e, num pool determinístico, isso remapeia assinantes.

O `show configuration compare` mostra a linha da lista que mudou e, embaixo do pool, o que ele passa a traduzir, em linhas `!`:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Mudam **no lugar**, sem derrubar ninguém: só o nome da lista e o que ela deixa de fora (as origens sem tradução, os públicos excluídos). Trocar a lista por outra que dá os mesmos endereços não derruba ninguém.

# Mover e renumerar entradas

| Comando | O que faz |
|---------|-----------|
| `ip prefix-list <lista> insert seq <n> before\|after seq <m>` | move a entrada `n` para antes ou depois da `m`, como no Junos; se não há número livre entre as duas, a lista inteira é renumerada de 10 em 10 na nova ordem, e a caixa avisa |
| `ip prefix-list <lista> resequence` | renumera de 10 em 10 |

A descrição de cada entrada vai junto.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**A descrição por entrada** é guardada pela própria caixa — o roteamento só tem descrição para a lista inteira — e aparece no `show configuration` no fim da linha da entrada. Uma entrada com descrição precisa de `seq`; digitada sem, a caixa dá a ela o `seq` que o roteamento daria.

# Como saber se deu certo

```
prisma> show cgnat pool <nome>
```

A tela mostra as linhas do dataplane para o pool e, embaixo, cada lado com a sua origem (`prefix-list CGN-IN` ou `typed`), o que ele traduz (`translated`, `public`) e o que as listas deixaram de fora (`untranslated`, `excluded`).

A trilha datada (`show cgnat history`) registra os mesmos conjuntos e os nomes das listas. Assim um mapeamento determinístico pode ser recalculado sabendo quais endereços ficaram fora.

# Próximo passo

* [Pool: a faixa de portas (`ports`)](/s/wiki/doc/pool-a-faixa-de-portas-ports-4kPl06LEev)
