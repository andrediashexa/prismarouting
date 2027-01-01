# Listas de AS-path, de comunidade e route-maps

Esta página mostra como escrever as listas de AS-path e de comunidade que uma política de roteamento consulta, e o que a caixa confere nelas. Ela faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).


:::info
**Em poucas palavras:** a caixa recusa na hora uma expressão que não compila. Uma expressão que compila mas casa demais não pode ser recusada; por isso a caixa conta quantos caminhos recebidos ela casa. Sempre ancore com `^` e `$`.

:::

# Os termos

* **AS-path** é a lista de sistemas autônomos (ASNs) por onde uma rota BGP passou.
* **Comunidade** é uma etiqueta que uma rota BGP carrega (por exemplo `65000:666`), usada para combinar tratamento entre redes.
* **Route-map** é a política: ela consulta essas listas em `match as-path`, `match community` e `match large-community`.

# Exemplo

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```


1. `AS-CLIENTES` casa caminhos feitos só do AS 65001, repetido uma ou mais vezes.
2. `CM-NAO-EXPORTAR` casa rotas com a comunidade `65000:666`.
3. `LC-REGIAO` casa rotas com a large community `65000:1:1`.

`?` e TAB completam os nomes que já existem na caixa, nos dois lugares: onde a lista é criada e onde a route-map a consulta.

As duas grafias de lista de comunidade valem como definição: `bgp community-list standard NOME` e `bgp community-list NOME`.

# Uma expressão que não compila é recusada na hora

O FRR compila a expressão **na hora de aplicar**, ou seja, no meio do commit. Aqui ela é compilada quando você digita:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

# Uma expressão que compila e casa a coisa errada

Esse é o erro comum, e ele **não** pode ser recusado — a expressão é legítima.

* `permit 65001` compila, é válida, e também casa `165001` e `650012`. Sem `^` e `$`, uma comparação exata vira comparação por pedaço.
* O `_` do FRR não é o caractere sublinhado: ele quer dizer **qualquer fronteira** — começo, fim ou separador entre ASNs.

Ler a própria expressão de volta não mostra isso. Contar contra os caminhos que a caixa **realmente recebeu** mostra:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

Se o número vier muito maior do que você esperava, falta âncora. Se vier zero, a lista existe e não filtra nada.


:::info
Quando a caixa ainda não recebeu nenhum caminho, o equipamento diz isso em vez de responder zero. "Casou 0" e "não havia contra o que casar" são respostas diferentes, e só uma delas fala da sua expressão.

:::

# Um nome que ninguém definiu é avisado

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

A cláusula commita e não casa nada enquanto a lista não existir. **Não é recusa**: o roteamento aceita a cláusula e passa a usá-la sozinho no momento em que a lista aparecer. Escrever a política primeiro e as listas depois é uma ordem de trabalho legítima, e recusar o commit por causa disso derrubaria junto qualquer outra mudança que estivesse nele.

O aviso continua valendo a leitura: se a lista não vai aparecer, o nome tem um erro de digitação e a cláusula não casa nada para sempre — e nada mais na caixa fala sobre isso.

# Como saber se deu certo

* `commit check` mostra as contagens e as recusas sem tocar na caixa;
* `show bgp ipv4 unicast` mostra os caminhos recebidos, que é contra o que a contagem foi feita;
* `show route` mostra o que **encaminha** — se a política era para tirar rota, é aí que ela some.

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [Route-maps: a política em si](/s/wiki/doc/route-maps-a-politica-em-si-su7Bq2sT7M) | Como uma route-map é lida, o que a caixa recusa e o que só avisa |
| [Faixa de prefixo (ge/le) e o anúncio do pool](/s/wiki/doc/faixa-de-prefixo-gele-e-o-anuncio-do-pool-wu4sAWJ2iy) | A conferência de `ge`/`le` numa prefix-list e o aviso de prefixo público não anunciado |

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
