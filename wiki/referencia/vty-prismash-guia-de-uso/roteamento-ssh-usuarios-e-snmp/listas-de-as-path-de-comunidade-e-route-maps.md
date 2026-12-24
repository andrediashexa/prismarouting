# Listas de AS-path, de comunidade e route-maps

As listas e as route-maps do roteamento. Esta página faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# Listas de AS-path e de comunidade

São elas que uma route-map consulta em `match as-path`, `match community` e `match large-community`.

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```

`?` e TAB completam os nomes que já existem na caixa, nos dois lugares: onde a lista é criada e onde a route-map a consulta.

## Uma expressão que não compila é recusada na hora

O FRR compila a expressão **na hora de aplicar**, ou seja, no meio do commit. Aqui ela é compilada quando você digita:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

## Uma expressão que compila e casa a coisa errada

Esse é o erro comum, e ele **não** pode ser recusado — a expressão é legítima. `permit 65001` compila, é válida, e também casa `165001` e `650012`: sem `^` e `$`, uma comparação exata vira comparação por pedaço.

E o `_` do FRR não é o caractere sublinhado: ele quer dizer **qualquer fronteira** — começo, fim ou separador entre ASNs.

Ler a própria expressão de volta não mostra isso. Contar contra os caminhos que a caixa **realmente recebeu** mostra:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

Se o número vier muito maior do que você esperava, falta âncora. Se vier zero, a lista existe e não filtra nada.


:::info
Quando a caixa ainda não recebeu nenhum caminho, o equipamento diz isso em vez de responder zero. "Casou 0" e "não havia contra o que casar" são respostas diferentes, e só uma delas fala da sua expressão.

:::

## Um nome que ninguém definiu é avisado

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

A cláusula commita e não casa nada enquanto a lista não existir. **Não é recusa**: o roteamento aceita a cláusula e passa a usá-la sozinho no momento em que a lista aparecer, então escrever a política primeiro e as listas depois é uma ordem de trabalho legítima — e recusar o commit por causa disso derrubaria junto qualquer outra mudança que estivesse nele.

O aviso continua valendo a leitura: se a lista não vai aparecer, o nome tem um erro de digitação e a cláusula não casa nada para sempre — e nada mais na caixa fala sobre isso.

As duas grafias de lista de comunidade valem como definição: `bgp community-list standard NOME` e `bgp community-list NOME`.

## Como conferir

* `commit check` mostra as contagens e as recusas sem tocar na caixa;
* `show bgp ipv4 unicast` mostra os caminhos recebidos, que é contra o que a contagem foi feita;
* `show route` mostra o que **encaminha** — se a política era para tirar rota, é aí que ela some.

# Route-maps: a política em si

Uma route-map é uma lista de cláusulas numeradas. Cada cláusula diz **a quais rotas se aplica** (`match`) e **o que muda nelas** (`set`). A primeira cláusula que casa decide; as de baixo não são consultadas.

```
ip prefix-list PL-MEUS-BLOCOS seq 10 permit 200.150.8.0/22

route-map RM-TRANSITO-OUT permit 10
 match ip address prefix-list PL-MEUS-BLOCOS
 set as-path prepend 65000 65000
exit
route-map RM-TRANSITO-OUT permit 20
exit

router bgp 65000
 address-family ipv4 unicast
  neighbor 200.150.0.2 route-map RM-TRANSITO-OUT out
 exit-address-family
 exit
```

`?` e TAB dentro da cláusula listam o que `match` e `set` entendem, e completam nomes que já existem na caixa: prefix-lists, listas de AS-path, listas de comunidade, outras route-maps e vizinhos.

## O que é recusado e o que é apenas dito

**Cláusula** `**deny**` **com** `**set**` **é recusada.** O `set` nunca roda — a rota foi negada. É engano toda vez.

**Cláusula** `**permit**` **sem** `**match**` **é avisada, não recusada.** Ela libera tudo. Isso é um jeito comum e proposital de terminar uma política — e é também exatamente o que uma política pela metade parece. O equipamento não consegue distinguir, e ninguém consegue depois, então ele fala:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

Se era a intenção, o aviso é ruído de uma linha. Se não era, é a diferença entre uma política que filtra e uma que deixa passar tudo.

`**set local-preference**` **com um valor que não é número é recusado.** A gramática do roteamento para essa cláusula aceita **qualquer palavra**: `set local-preference banana` é aceito no prompt, passa no `commit check` e vai parar na configuração em vigor do BGP — onde não ajusta nada. A cláusula fica lá, com cara de política, sem fazer nada:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

O equipamento recusa aqui porque o roteamento não recusa em lugar nenhum. É o contrário de `maximum-paths` e `set weight`, em que o roteamento é a autoridade e recusa no `commit`: ali o equipamento só informa a faixa e deixa a recusa com quem manda.

A recusa **só sai para o que esta mudança está pedindo**. Um `set local-preference` desses que a caixa já carregava não volta a ser recusado em todo commit: uma caixa com uma linha dessas na configuração em vigor ficaria com todo commit recusado, inclusive os que não têm nada a ver com route-map, e recusar uma mudança por causa de um estado que já estava lá tranca o operador para fora do próprio equipamento.

**Cláusula que nenhuma rota alcança é avisada.** Se a cláusula 10 libera tudo, a 20 nunca é consultada. Os números de sequência são seus e o equipamento não renumera nada — mas uma política que parece certa e não faz nada merece uma frase.

Quem manda na ordem é o **número de sequência**, não a ordem em que as cláusulas foram digitadas. Inserir uma cláusula 5 depois de já existir uma 10 que libera tudo põe a nova na frente, e é para isso que os números existem: o equipamento lê na mesma ordem que o roteamento e não avisa nada.

`on-match next` e `continue` mudam esse percurso — a cláusula que casa não termina a política, a leitura segue adiante. Numa route-map que tem uma dessas, o equipamento não diz mais quais cláusulas são alcançáveis: para onde a leitura vai depende de a cláusula ter casado ou não, e isso não está na configuração.

## O que não foi conferido aparece marcado

A maior parte de uma route-map continua passando direto para o roteamento. Sem marcação, quem lê a configuração não distingue o que foi conferido do que foi apenas repassado — e acaba lendo garantia nos dois:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

A marca é só da exibição: ela não vai para a configuração salva, nem para uma revisão de rollback, nem para o roteamento. E se você copiar a tela para um arquivo e carregar de volta, ela é retirada na leitura — a tela e o arquivo não divergem.

## Como conferir

* `show running-config` mostra as route-maps como o equipamento as lê de volta, com o que não foi conferido marcado;
* `commit check` mostra os avisos sem tocar na caixa;
* `show route` mostra o que **encaminha** — se a política era para mudar o caminho, é aqui que a mudança aparece.

### Faixa de prefixo: `ge` e `le`

Numa entrada de prefix-list com `ge` e `le`, vale `comprimento da máscara ≤ ge ≤ le ≤ 32` (ou `≤ 128`, em IPv6). Quando não vale, a linha é recusada no `commit` e no `commit check`, com o nome da sentença:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

A sentença que foi recusada vai numa **linha própria**, inteira, embaixo do motivo - é assim que ela continua procurável na tela do `show configuration`, que é onde você vai corrigi-la.

Repare que no motivo o prefixo aparece normalizado - `10.12.0.0/8` vira `10.0.0.0/8`, porque `/8` só olha o primeiro octeto. A linha de baixo traz a sentença como você a escreveu, e é por ela que se procura.


:::info
Essa recusa acontece **antes** de a linha chegar ao roteamento. É de propósito: recusada mais adiante, ela também derrubava o commit seguinte, com a mesma mensagem apontando para um prefixo que não estava em configuração nenhuma — nem a em vigor, nem a candidata. Quem visse aquilo procuraria o prefixo na própria configuração e não acharia nada para corrigir.

:::

## O prefixo público de um pool precisa ser anunciado

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

As duas últimas linhas são a parte acionável: o aviso não só diz que falta anúncio, diz as duas linhas que resolvem quando é aqui que se quer anunciar.

Esta é a única verificação que cruza as duas metades do equipamento. Configure o CGNAT certo, configure o BGP certo, e o serviço pode estar morto assim mesmo: se nada anuncia um prefixo que **cobre** o lado público do pool, todo assinante atrás dele é traduzido para um endereço que a internet não sabe devolver. O tráfego sai e nada volta.

As duas metades são configuradas em lugares diferentes, por pessoas diferentes, em dias diferentes — e nada ligava uma à outra.


:::info
O aviso entende **cobertura**, não igualdade: anunciar `200.150.0.0/24` cobre um pool em `200.150.0.16/28`.

Ele **não recusa** o commit — anunciar de outro equipamento é um desenho legítimo. E ele **se cala** quando há `redistribute`, porque aí não consegue saber. Um aviso que dispara numa caixa que funciona é ignorado, e o próximo, verdadeiro, é ignorado junto.

:::

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
