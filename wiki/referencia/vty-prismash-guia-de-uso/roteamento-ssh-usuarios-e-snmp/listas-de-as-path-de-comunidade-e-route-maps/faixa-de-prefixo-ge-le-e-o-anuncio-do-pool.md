# Faixa de prefixo (ge/le) e o anúncio do pool

Esta página traz duas conferências que a caixa faz entre a configuração e o roteamento: a faixa `ge`/`le` de uma prefix-list e o aviso quando o prefixo público de um pool não é anunciado.

# Faixa de prefixo: `ge` e `le`

Numa entrada de prefix-list, `ge` ("maior ou igual") e `le` ("menor ou igual") dizem quais tamanhos de máscara a entrada casa.

A regra é: `comprimento da máscara ≤ ge ≤ le ≤ 32` (ou `≤ 128`, em IPv6). Quando não vale, a linha é recusada no `commit` e no `commit check`, com o nome da sentença:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

* A sentença recusada vai numa **linha própria**, inteira, embaixo do motivo. É assim que ela continua procurável na tela do `show configuration`, que é onde você vai corrigi-la.
* No motivo, o prefixo aparece normalizado: `10.12.0.0/8` vira `10.0.0.0/8`, porque `/8` só olha o primeiro octeto. A linha de baixo traz a sentença como você a escreveu, e é por ela que se procura.


:::info
Essa recusa acontece **antes** de a linha chegar ao roteamento. É de propósito: recusada mais adiante, ela também derrubava o commit seguinte, com a mesma mensagem apontando para um prefixo que não estava em configuração nenhuma — nem a em vigor, nem a candidata. Quem visse aquilo procuraria o prefixo na própria configuração e não acharia nada para corrigir.

:::

# O prefixo público de um pool precisa ser anunciado

Esta é a única verificação que cruza as duas metades do equipamento. Você pode configurar o CGNAT certo e o BGP certo, e o serviço estar morto assim mesmo: se nada anuncia um prefixo que **cobre** o lado público do pool, todo assinante atrás dele é traduzido para um endereço que a internet não sabe devolver. O tráfego sai e nada volta.

As duas metades são configuradas em lugares diferentes, por pessoas diferentes, em dias diferentes — e nada ligava uma à outra. Agora o `commit` avisa:

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

As duas últimas linhas são a parte acionável: elas dizem as duas linhas que resolvem quando é nesta caixa que se quer anunciar.


:::info
O aviso entende **cobertura**, não igualdade: anunciar `200.150.0.0/24` cobre um pool em `200.150.0.16/28`.

Ele **não recusa** o commit — anunciar de outro equipamento é um desenho legítimo. E ele **se cala** quando há `redistribute`, porque aí não consegue saber. Um aviso que dispara numa caixa que funciona é ignorado, e o próximo, verdadeiro, é ignorado junto.

:::

# Ver também

* [Listas de AS-path, de comunidade e route-maps](/s/wiki/doc/listas-de-as-path-de-comunidade-e-route-maps-ZtxK9WLZU8) — a página que reúne este assunto
* [Pool: lados dados por prefix-list](/s/wiki/doc/pool-lados-dados-por-prefix-list-xuUzcIb2Do) — como um pool lê uma prefix-list como endereços
