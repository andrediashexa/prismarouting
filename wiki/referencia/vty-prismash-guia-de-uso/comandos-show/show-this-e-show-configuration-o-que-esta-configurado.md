# show this e show configuration: o que está configurado

Esta página mostra como ver a configuração do bloco em que você está, e como saber quais linhas a caixa conferiu e quais só repassou ao roteamento. Use enquanto edita, antes do `commit`.


:::info
**Em poucas palavras:** `show this` mostra a **candidata** (o que você está construindo) só do nível em que você está. A marca `<- not checked` diz que a caixa não tem gramática para aquela linha e a entregou ao roteamento como foi digitada.

:::

# `show this`: o que há na hierarquia em que estou

Dentro de um bloco de configuração, `show this` mostra o que aquele bloco tem, e nada acima dele:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

Mostra a **candidata**, não a configuração em vigor: quem está no meio de uma edição pergunta sobre o que está construindo.

**Por que** `**policy**` **e** `**mode**` **aparecem sem você ter digitado.** Não é a tela acrescentando nada. São os três campos que todo pool tem por construção (`block-size`, `policy` e `mode`), e um pool sem eles não existe. Se a tela os omitisse quando estão no valor padrão, ela deixaria de dizer o que o pool está fazendo enquanto o pool continua fazendo. É a mesma razão pela qual `no policy` é recusado.

## O que cada nível mostra

| Onde você está | O que `show this` mostra |
|----------------|------------------------|
| Dentro de um pool | O bloco como se digita ali: `pool residential` e os campos |
| Em `cgnat`     | O que o nível tem      |
| Em `nat`       | O bloco inteiro        |
| Em `system` e nos níveis abaixo dele | O que aquele nível tem |

`show configuration` e `show running-config` mostram a caixa inteira:

* o CGNAT como o bloco `nat` > `cgnat` (pools e ajustes globais, na ordem em que se digita);
* o lado de CGNAT de cada interface (`cgnat inside` ou `cgnat outside`) dentro do bloco da própria interface;
* as rotas estáticas num bloco `router static`.

É também como o `save` grava. Por isso copiar a tela para um arquivo e carregá-lo de volta funciona.

O prompt nomeia onde você está, inclusive qual pool ou qual interface (`[edit interface enp2s0]`), para que a próxima declaração não caia no bloco errado.

# O que a caixa conferiu, e o que ela apenas repassou

O `prismash` conhece parte das sentenças de roteamento e repassa o resto ao roteamento sem ler. A tela marca a diferença:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

**O que a marca** `**<- not checked**` **quer dizer:** esta caixa não tem gramática para esta linha e a entregou ao roteamento exatamente como foi digitada.

* **Não** quer dizer que a linha esteja errada. Muita configuração correta de FRR passa por aqui.
* Quer dizer que quem conferiu foi o roteamento, no `commit`, e não o `prismash`, no prompt.

**O que decide a marca** é a mesma lista que o `?` oferece naquele bloco. Por isso a **mesma** sentença pode sair marcada num lugar e não em outro: `soft-reconfiguration inbound` é conhecida dentro de `address-family` e não é conhecida direto dentro de `router bgp`.

**Onde aparece:** em `show configuration`, `show running-config` e `show this`. A mais útil é a do `show this`, porque aparece **enquanto você ainda está digitando**, e não depois.

**Num bloco que a caixa não modela de jeito nenhum**, a marca vem já no cabeçalho. A notícia ali é que nada daquele bloco foi lido:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

## A marca é só de tela

* Ela não entra no arquivo que o `save` grava, não vai para o roteamento no `commit` e não aparece nas revisões de rollback: o arquivo que a caixa lê no boot precisa ser um arquivo que o roteamento aceita.
* Copiar a tela marcada para um arquivo e carregá-la de volta funciona: a caixa tira a marca e a linha final na leitura.
* A linha final (`! prismash: ...`) só aparece quando há alguma coisa marcada. Um aviso que aparece sempre é um aviso que ninguém lê.

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — `show configuration compare`, `show rollback` e os outros comandos de configuração
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
