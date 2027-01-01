# Limites por assinante

Esta página mostra como limitar quantas sessões um assinante segura e quantas ele abre por segundo, para que um host infectado não esgote o próprio bloco nem o pool.


:::info
**Em poucas palavras:** `max-sessions` limita as sessões simultâneas e `max-session-rate` limita as sessões novas por segundo. **Zero significa ilimitado.** Os dois são aplicados sem derrubar ninguém e nunca fecham sessões que já existem.

:::

# Configurar os limites

Os dois limites são por pool. Zero significa ilimitado, para que uma configuração escrita antes de esses limites existirem não passe a recusar, numa versão nova, nada que funcionava ontem.

```
configure
 nat
  cgnat
   pool residencial
    max-sessions 512
    max-session-rate 50
    exit
   exit
  exit
 commit
```

| Limite | O que conta | O que impede |
|--------|-------------|--------------|
| `max-sessions` | sessões simultâneas de um assinante | um assinante segurando mais mapeamentos do que foi vendido a ele |
| `max-session-rate` | sessões novas por segundo | uma varredura, que fica abaixo de qualquer teto de simultâneas enquanto consome o bloco na velocidade em que os temporizadores liberam |

* Os dois são aplicados **no lugar**, sem derrubar ninguém.
* `no max-sessions` ou `no max-session-rate` volta a ilimitado.
* O teste acontece **antes** de uma porta ser tirada do bloco: um pacote recusado por limite não consome porta nenhuma.

## A taxa é um balde de fichas

A taxa é um **balde de fichas**, não uma janela de um segundo. Pense num balde que recebe fichas no ritmo configurado e guarda no máximo o valor de um segundo: cada sessão nova gasta uma ficha.

Uma janela de um segundo deixaria um scanner gastar o orçamento de duas janelas em cima da virada, que é exatamente a rajada que o limite existe para impedir. Com o balde, a rajada permitida é um número que você escolheu, e não um efeito de quando o relógio virou.

# O que os limites não recusam

* **Mapeamentos abertos por um ALG.** Um **ALG** é a parte da caixa que entende protocolos que anunciam portas dentro dos dados (dado de FTP, porta de mídia anunciada, chamada PPTP). Um mapeamento aberto por um ALG em nome de uma conexão de controle nunca é recusado por nenhum dos dois limites: uma porta anunciada que não funciona é justamente a falha que o ALG existe para evitar. Esses mapeamentos ainda **contam** para o total simultâneo, porque ocupam porta como qualquer outro.
* **Sessões que já existem.** Um limite nunca fecha uma sessão aberta. Ele limita o que pode ser criado; derrubar mapeamentos anteriores faria de configurar um limite uma parada por conta própria.

Para encerrar as sessões de um assinante sem mexer na configuração:

```
clear cgnat subscriber <ip>
```

# Como saber se deu certo

```
show cgnat subscriber <ip do assinante>
```

Os contadores `session cap` e `rate cap` da linha de recusas mostram quando cada limite agiu. `rate cap` subindo sozinho costuma ser infecção.

# Ver também

* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — a visão geral e a tabela dos contadores
* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)
