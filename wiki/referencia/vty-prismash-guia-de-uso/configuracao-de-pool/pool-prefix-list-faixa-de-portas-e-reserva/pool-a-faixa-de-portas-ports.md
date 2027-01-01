# Pool: a faixa de portas (ports)

Esta página mostra como a caixa confere o `ports <min> <max>` de um pool, e o que cada recusa quer dizer. A faixa diz quais portas de cada endereço público o pool pode usar.


:::info
**Em poucas palavras:** cada ponta é conferida na hora em que você digita. Se a faixa é pequena demais para caber um bloco, isso só aparece no `commit`, porque depende do `block-size`.

:::

# Exemplo

```
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
```

O pool usa as portas de 1024 a 65535 de cada endereço público. Sem `ports`, vale a faixa do próprio equipamento.

# As duas pontas são conferidas na hora

Uma porta é um número de 16 bits. Se `ports 70000 80000` fosse aceito, o que chegaria ao dataplane seria `4464-14464`, e a partir daí nenhuma recusa conseguiria nomear os 70000 — o número já não existiria. Então cada ponta é recusada onde você a digita, e a recusa diz **qual das duas**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Algo que não é número responde por extenso, porque a ação é outra — não é escolher outro valor, é escrever um número:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Duas portas legítimas na ordem errada são uma recusa diferente, de propósito: a faixa não é o que está errado ali.

```
error: invalid argument: ports 9000 100: the max is below the min
```

# A faixa precisa caber um bloco: conferido no `commit`

A terceira coisa que pode estar errada só aparece no `commit`: uma faixa estreita demais para caber **um bloco**. Ela depende do `block-size`, que você pode digitar depois do `ports`; conferir na linha recusaria uma ordem de edição legítima. Então a pergunta é feita uma vez, com o pool pronto:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

As duas linhas de configuração saem inteiras, cada uma na sua linha: é uma delas que você vai editar, e as duas carregam os números que você vai comparar.

| Recusa | O que fazer |
|--------|-------------|
| `ports min ...: expected 1-65535` ou `ports max ...` | digite uma porta de 1 a 65535 naquela ponta |
| `expected a number 1-65535` | escreva um número |
| `the max is below the min` | inverta a ordem das portas |
| `block-size ... exceeds the ... usable ports` | aumente a faixa ou diminua o bloco |

# Próximo passo

* [Pool: quantas portas um assinante pode ter](/s/wiki/doc/pool-quantas-portas-um-assinante-pode-ter-MaODAV2q9g)
