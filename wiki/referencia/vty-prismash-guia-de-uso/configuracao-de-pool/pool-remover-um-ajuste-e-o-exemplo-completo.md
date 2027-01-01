# Pool: remover um ajuste e o exemplo completo

Esta página mostra como tirar um ajuste de um pool com `no`, o que cada remoção faz, e traz um pool inteiro de exemplo. Ela faz parte de [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).


:::info
**Em poucas palavras:** `no <ajuste>`, dentro do pool, tira o ajuste e o pool volta a **herdar** o padrão. Três campos (`block-size`, `policy`, `mode`) não podem ser tirados, só trocados. O pool NAT64 tem página própria: [Pool NAT64: assinantes só IPv6](/s/wiki/doc/pool-nat64-assinantes-so-ipv6-17ba8jFwFF).

:::

# Removendo um ajuste: `no`

Dentro do bloco do pool, `no <ajuste>` tira o ajuste. `no ?` lista o que pode ser tirado, e `?` depois da palavra continua oferecendo o argumento:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

**Tirar não é o mesmo que ajustar para o padrão.** Tirar um timeout, um ALG ou um limite faz o pool voltar a **herdar** o global, e a linha desaparece da configuração em vez de aparecer nela com um número. Exemplo: depois de `no timeout udp`, um `timeout udp 300` global mudado mais tarde passa a valer para o pool de novo.

# Três ajustes não podem ser removidos

`block-size`, `policy` e `mode` **sempre têm um valor**. Não existe pool sem tamanho de bloco, sem política e sem modo. Então `no block-size 512` não teria o que significar: tirar a linha não tiraria o ajuste, só faria a configuração parar de dizer o que o pool continua fazendo.

Digitar `no block-size 512` dentro do pool é recusado, e a recusa diz o que fazer no lugar:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` e `mode` respondem do mesmo jeito, trocando o nome do campo e o que digitar no lugar: `policy interleaved|blocked` e `mode deterministic|bpa`.

Para mudar qualquer um dos três, digite o valor que você quer. São campos de mapeamento: a mudança reconstrói o pool e exige `commit remap`.

# `ports`, `vrf` e `outside-vrf` voltam a um estado "não dito"

Estes três aceitam `no`. O estado para onde eles voltam não é um valor: é a **ausência** dele, que significa outra coisa.

| Comando | Para onde volta |
|---------|-----------------|
| `no ports` | a faixa de portas do próprio equipamento |
| `no vrf` | atende **todas** as VRFs, que não é a mesma resposta que `vrf 0` |
| `no outside-vrf` | deixa o tráfego traduzido onde ele já estava |

Os três também são campos de mapeamento: removê-los reconstrói o pool.

# Remover algo que não está lá

`no prefix-inside 10.0.0.0/8` num pool que não tem esse prefixo é recusado, com o prefixo escrito de volta. O pool continua com o prefixo que você queria; quase sempre o que aconteceu foi um erro de digitação:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

Já `no timeout udp` num pool que não sobrescreve o timeout de UDP é aceito em silêncio. O estado depois é exatamente o pedido: este pool não sobrescreve nada.

# Exemplo completo

Um pool do zero até salvar, com as interfaces e a conferência antes de aplicar:

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. `nat` > `cgnat` > `pool residencial` cria o pool, e as linhas seguintes definem os campos.
2. Os blocos `interface` marcam a porta dos assinantes (`cgnat inside`) e a de saída (`cgnat outside`).
3. `show configuration compare` mostra o que vai mudar.
4. `commit check` valida sem aplicar.
5. `commit comment` aplica e deixa uma nota na revisão.
6. `save` grava no disco, para sobreviver ao reboot.

O exemplo usa `mode deterministic`, o padrão. Para BPA, troque a linha por `mode bpa` e configure a exportação do registro ([Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ)).


:::warning
**O caminho até o pool mudou.** A forma de uma linha só (`nat cgnat pool residencial`, ou a mais antiga `cgnat pool residencial`) **não é mais aceita**, nem digitada nem num arquivo salvo. Depois de atualizar uma caixa, rode `save` antes de reiniciar: ele reescreve o arquivo já no bloco `nat` > `cgnat`, e o boot seguinte lê o arquivo inteiro.

:::

# Como saber se deu certo

`show configuration compare` responde `no differences` depois do `commit`, e `show cgnat pool residencial` mostra o pool com os campos que você digitou.

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a página que reúne este assunto
