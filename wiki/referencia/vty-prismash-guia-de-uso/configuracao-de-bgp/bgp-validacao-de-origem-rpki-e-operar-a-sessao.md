# BGP: validação de origem (RPKI) e operar a sessão

A validação de origem por RPKI, e o que se digita quando uma sessão está errada. Esta página faz parte de [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).

# Validação de origem (RPKI)

Um provedor que valida origens no resto da rede não deveria ter, na borda, uma caixa que aceita o que lhe disserem. O roteamento desta caixa fala RTR: ele se liga a um validador que você já opera e passa a marcar cada rota aprendida como `valid`, `invalid` ou `notfound`, para que a sua política decida o que fazer com cada uma.

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

A primeira cláusula descarta o que o validador reprova; a segunda deixa passar todo o resto. Sem a segunda, a route-map nega tudo no fim — que é o comportamento normal de uma política, e aqui filtraria a sessão inteira em vez de filtrar só o inválido.

## O que o bloco `rpki` entende

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `rpki cache tcp` | `<host> <porta> [source <A.B.C.D>] preference <1-255>` | um validador, por RTR sobre TCP |
| `rpki cache ssh` | `<host> <porta> <usuário> <chave-privada> [known-hosts] [source <A.B.C.D>] preference <1-255>` | um validador, por RTR sobre SSH |
| `rpki polling_period` | `<1-86400>` | segundos entre as atualizações |
| `rpki expire_interval` | `<600-172800>` | segundos até descartar o que o validador mandou |
| `rpki retry_interval` | `<1-7200>` | segundos até tentar de novo um validador perdido |
| `rpki reset` |           | descarta o que os validadores mandaram e pergunta de novo |

## A palavra do transporte não é opcional

A forma é `rpki cache tcp <host> <porta> [source <A.B.C.D>] preference <1-255>`, ou `rpki cache ssh ...`. Omitir o `tcp` não é um atalho: é um comando desconhecido, e a caixa o recusa como recusaria qualquer palavra que não existe.

## É um módulo, e um módulo que não está carregado não existe

O suporte a RPKI vem num pacote separado do roteamento, `frr-rpki-rtrlib`. A appliance já o instala. O sintoma de quando ele falta é enganoso e vale reconhecer:

```
bgpd is not running
```

Toda e qualquer palavra de RPKI responde isso — porque o roteamento se recusa a subir quando mandam carregar um módulo que ele não acha. A resposta aponta para o lugar errado: parece roteamento caído, é módulo ausente. Por isso o autoteste de boot confere o módulo **pelo nome**, e não pela versão do roteamento, que informa suporte a RPKI esteja o módulo presente ou não.

## As duas coisas que o `commit` avisa

Escrever a política antes de configurar o cache é uma ordem legítima de trabalho, então nenhuma das duas é recusa — mas as duas mudam o que a política faz, e em silêncio.

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

Sem cache, tudo é `notfound`, e é disso que o aviso trata: uma cláusula em `notfound` casa **todas** as rotas da caixa. O outro lado também é avisado, com a frase equivalente — uma cláusula em `valid` ou `invalid` não casa **nenhuma**, porque sem validador nenhuma rota chega a ser uma coisa nem outra. A mesma política, com e sem cache, faz coisas opostas.

## A falha que isso evita, e a que isso cria


:::warning
Um validador que caiu acaba marcando **tudo** como `notfound`. Uma política que nega `invalid` continua funcionando nesse estado; uma política que trata `notfound` como suspeito passa a degradar todas as rotas da caixa no dia em que o cache ficar fora — e cache fora é coisa ordinária, não catástrofe.

:::

Essa é a razão de a recomendação ser negar `invalid` e não desconfiar de `notfound`. A primeira falha fechada para o que o validador reprova; a segunda falha fechada para a internet inteira.

## O que a caixa diz quando o cache some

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

As duas metades dessa segunda frase importam. A validação **não** para na hora: a tabela de prefixos que o cache já mandou continua valendo, e só expira depois do `expire_interval` do próprio roteamento — 7200 segundos por padrão. Dizer "nada está validado" mandaria você procurar um incidente que ainda não começou; dizer só "cache fora" esconderia que ele vai começar.


:::info
Em `show rpki cache-connection`, a linha de cabeçalho `**Connected to group 1**` continua lá enquanto o cache estiver configurado — medido setenta segundos depois do validador ter sido morto, ela ainda dizia *Connected*. Quem responde a verdade é o marcador `**(connected)**` de cada cache, que some em menos de um segundo. Tudo neste produto lê o marcador; ao conferir na mão, leia o marcador também.

:::

# Operar a sessão: o que se digita quando algo está errado

## `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

A última linha é a que existe só aqui. Uma sessão Established carregando 412 prefixos é uma resposta verdadeira para **outra** pergunta: quem encaminha é a tabela do dataplane, e um prefixo que o roteamento tem e o dataplane não recebeu não move pacote nenhum. Quando os dois discordam:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

A contagem é do total, não por sessão. A tabela de encaminhamento não guarda por qual sessão a rota chegou, e pôr um número por vizinho ali seria pôr um número que não se sustenta.

Num hub, as sessões aceitas de uma faixa de escuta vêm marcadas com `*`, e uma linha a mais as conta contra o limite:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

## Rotas que o equipamento não está guardando

`show bgp neighbor <endereço> received-routes` mostra o que o vizinho mandou **antes** da política de entrada — e isso o equipamento só tem se mandaram guardar. Sem `soft-reconfiguration inbound` a tabela sai vazia, e "não recebi rota" e "não estou guardando" são respostas diferentes para se olhar durante um incidente:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <endereço> soft in` recusa pelo mesmo motivo, e a saída que ele oferece é a que sempre funciona: reiniciar a sessão e pegar as rotas de novo.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

As duas recusas vêm em linhas dentro da largura do console. Por um tempo o veredito e a primeira explicação saíam grudados numa linha só, que media de 92 a 106 colunas numa tela de 79.

E repare que o veredito **começa pelo endereço**, sem a palavra `neighbour` na frente. Ela saiu porque o endereço logo a seguir já diz de quem se fala, e ela custava dez colunas numa linha que o equipamento não quebra: com um vizinho IPv6 no lugar de um IPv4, o veredito chegava a 87 colunas numa tela de 79. O endereço do vizinho entra em todas as linhas desta recusa, então é ele que manda na largura de todas elas — e é por isso que a palavra a mais era a primeira a sair.

## E quando quem não responde é o roteamento

São **três** respostas e não duas. "O vizinho não guarda" é uma leitura da configuração que está valendo — e numa caixa cujo roteamento não está respondendo não há configuração lida: não há leitura nenhuma. Dizer ali que falta o `soft-reconfiguration inbound` mandaria você acrescentar uma linha que a caixa talvez já tenha, por um daemon que não está de pé para recebê-la, e apontaria para um comando que pergunta ao mesmo roteamento calado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

O `clear bgp <endereço> soft in` responde do mesmo jeito, e acrescenta a parte que importa ali: `**clear bgp**` **sozinho também não resolveria**, porque quem segura a sessão é justamente o roteamento que está calado.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

O veredito dessas duas **não carrega o endereço do vizinho**, e isso é deliberado: o endereço vai na linha de baixo. A primeira linha não é quebrada por ninguém, e com um vizinho IPv6 no meio dela ela chegaria a 99 colunas numa tela de 79.

Uma tabela vazia numa caixa dessas é o plano de controle da **sua** caixa fora do ar, e não o vizinho sem mandar rota. São problemas diferentes e é o que essa terceira resposta existe para separar.

## `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

É operacional: não muda nada em disco. Exige conta de administrador, porque reiniciar sessão é uma queda de propósito.

## Manutenção sem derrubar tráfego

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

RFC 8326. Antes de uma manutenção, o tráfego **escoa** em vez de cair: os anúncios saem marcados com a comunidade de graceful shutdown, e as rotas que esta caixa recebeu passam a ter preferência local zero — ou seja, ela deixa de ser o caminho preferido enquanto quem tiver outro caminho assume.

`no bgp graceful-shutdown` desfaz as duas coisas. Uma chave de manutenção que não volta não é uma chave de manutenção.


:::info
Confira pelo efeito, não pelo texto: `show bgp <prefixo>` no vizinho deve mostrar a comunidade `gracefulShutdown`, e `show bgp <prefixo>` aqui deve mostrar preferência local 0. Se a configuração tem a linha e o vizinho não vê a comunidade, a sessão não reanunciou ainda.

:::

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a página que reúne este assunto
