# BGP: quando o validador RPKI cai

Esta página explica o que acontece com as rotas quando o validador RPKI fica fora, e como a caixa avisa. É por causa disso que a política recomendada nega `invalid` e não desconfia de `notfound`.


:::info
**Em poucas palavras:** a validação não para na hora. A caixa continua usando o que o cache já mandou até o `expire_interval` (7200 segundos por padrão); depois, toda rota vira `notfound`. O `show bgp summary` diz as duas coisas.

:::

# Por que negar só `invalid`


:::warning
Um validador que caiu acaba marcando **tudo** como `notfound`. Uma política que nega `invalid` continua funcionando nesse estado. Uma política que trata `notfound` como suspeito passa a degradar todas as rotas da caixa no dia em que o cache ficar fora, e cache fora é coisa ordinária, não catástrofe.

:::

A primeira falha fechada para o que o validador reprova; a segunda falha fechada para a internet inteira.

# O que a caixa diz

Com o cache de pé, o resumo do BGP diz assim:

```
  RPKI: 1 of 1 cache(s) connected
```

E quando ele some:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

As duas metades da segunda frase importam:

* **A validação não para na hora.** A tabela de prefixos que o cache já mandou continua valendo, e só expira depois do `expire_interval` do próprio roteamento: 7200 segundos por padrão.
* **Mas ela vai expirar.** Dizer "nada está validado" mandaria você procurar um incidente que ainda não começou; dizer só "cache fora" esconderia que ele vai começar.

# Conferir na mão


:::info
Em `show rpki cache-connection`, a linha de cabeçalho **Connected to group 1** continua lá enquanto o cache estiver configurado. Medido setenta segundos depois de o validador ter sido morto, ela ainda dizia *Connected*. Quem responde a verdade é o marcador **(connected)** de cada cache, que some em menos de um segundo. Tudo neste produto lê o marcador; ao conferir na mão, leia o marcador também.

:::

# Ver também

* [BGP: validação de origem (RPKI) e operar a sessão](/s/wiki/doc/bgp-validacao-de-origem-rpki-e-operar-a-sessao-ffzE1SG8ip) — a página que reúne este assunto
* [BGP: validação de origem (RPKI)](/s/wiki/doc/bgp-validacao-de-origem-rpki-efxFo67xJV) — o bloco `rpki` e o `expire_interval`
