# CGNAT 6: conferir com um assinante

Último passo do roteiro de CGNAT: conferir o pool, ver um assinante de verdade antes e depois de navegar, e responder quem estava atrás de um endereço público e de uma porta.

# 10. O pool

```
prisma> show cgnat pool
```

```
pool residencial [deterministic / interleaved]
  inside       100.64.0.0+1024 (1024 addresses, 1 range(s))
  outside      203.0.113.0+16 (16 addresses, 1 range(s))
  ports        1024-65535 (64512 per IP)
  block        512 ports -> 126 blocks per public IP
  sharing      126:1
  per sub      512 ports (one block)
  capacity     2016 subscribers (usable 1024)
```

`capacity` é quantos assinantes os endereços públicos comportam. `usable` é quantos o `prefix-inside` tem. Se `usable` for maior que `capacity`, faltam endereços públicos.

# Um assinante, antes de navegar

No determinístico a caixa já sabe o endereço e as portas dele:

```
prisma> show cgnat subscriber 100.64.0.5
```

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  no live state: this subscriber holds no block and has no sessions on this box
```

# O mesmo assinante, depois de abrir uma página

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  block 0  203.0.113.5  ports 1024-1535   3 of 512 in use (0%), 509 free
           tcp 3, udp 1, other 0, of 512 ports each
  sessions 4   refusals: ports 0, session cap 0, rate cap 0
```

* `3 of 512 in use` são as portas em uso naquele momento pelo protocolo que mais usa.
* A linha de baixo separa: o bloco tem 512 portas de TCP **e** 512 de UDP, e a mesma porta pública serve aos dois ao mesmo tempo (até a 0.162.12, os dois dividiam as 512).
* `refusals` em zero quer dizer que nada dele foi recusado por falta de porta.


:::info
O tráfego do assinante para a **própria caixa** (o `ping` para o gateway `100.64.0.1`, um `ssh` ou uma consulta DNS a ela) não é traduzido nem abre sessão. Ele chega à caixa com o endereço do assinante, e `show cgnat drops` o conta em `everything else it counted`, na linha `packets to this box itself, left untranslated`. Não é perda.

:::

# Quem está perto de encher o bloco, e o que não passou

```
prisma> show cgnat top
```

```
subscriber       pool               ports  full  blocks  refusals   tcp   udp
100.64.0.5       residencial      3/512      0%       1         0     3     1
1 subscriber(s) holding blocks
```

```
prisma> show cgnat drops
```

```
bpa-in2out
  nothing dropped
  everything else it counted
            14  packets translated
             3  sessions created
```

# Quem estava atrás deste endereço e desta porta?

É a pergunta de um ofício ou de uma denúncia de abuso:

```
prisma> show cgnat translation 203.0.113.5 1029
```

```
203.0.113.5:1029  ->  100.64.0.5
  pool residencial, block 5, DETERMINISTIC
  from the FORMULA. It holds for any instant, past or present, as long as this pool's addresses and block size have not changed since. No allocation record is involved.
```

No determinístico essa resposta vale para qualquer momento, passado ou presente, enquanto os endereços e o `block-size` do pool não mudarem. É por isso que mudar o mapeamento de um pool em uso não é trivial.


:::warning
**Mudar** `**prefix-inside**`**,** `**prefix-outside**`**,** `**block-size**`**,** `**ports**`**,** `**policy**` **ou** `**mode**` **num pool em uso muda o endereço e as portas de quase todo mundo, e derruba todas as sessões do pool.** A caixa não deixa isso acontecer por engano: o `commit` recusa, diz quantos assinantes mudam e pede que você confirme pelo nome.

```
error: this change re-maps subscribers that already have mappings
    1008 of 1024 subscribers change public address or port block; 0 hold live
    state right now
```

Para crescer sem derrubar ninguém, o caminho é um **segundo pool**. Ver [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u).

:::

# Como saber se deu certo

Confira a lista completa em [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7).
