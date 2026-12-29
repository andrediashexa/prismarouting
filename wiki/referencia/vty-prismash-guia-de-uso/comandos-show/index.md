# Comandos show

O que cada `show` do `prismash` responde, como filtrar a saída e como ler as telas que mais importam numa investigação. Para quem opera a caixa e precisa saber qual comando responde a pergunta que tem na mão.

Os comandos `show` funcionam nos modos operacional **e** de configuração, em qualquer nível.

## `show cgnat`

As quatro primeiras respondem a pergunta de um operador em vez de reportar um contador. Todas tiram a resposta do **dataplane**, e todas são respondidas aqui: um operador que precisasse descer até a linha de comando do dataplane para diagnosticar seria um operador para quem esta VTY é decoração.

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat subscriber` | `<endereço-interno>` | tudo sobre um assinante |
| `show cgnat translation` | `<endereço-público> <porta> [at <tempo>]` | quem estava atrás de um endereço público e porta; com `at`, num instante passado |
| `show cgnat top` | `[<n>]`   | assinantes mais próximos de esgotar seus blocos |
| `show cgnat drops` |           | por que pacotes não passaram |
| `show cgnat pool` | `[<pool>]` | pools configurados, a capacidade de cada um e a distribuição de quanto os assinantes usam do próprio bloco; com o nome, um pool só, mais o que ele traduz e para onde, e de qual prefix-list cada lado veio |
| `show cgnat session` |           | sessões ativas por thread |
| `show cgnat memory` |           | a memória do CGNAT: quanto o heap tem, quanto está em uso, quantas sessões ainda cabem e o valor dado |
| `show cgnat blocks` |           | blocos alocados em `mode bpa`, e quantos um encaminhamento de porta prende |
| `show cgnat logging` |           | estado da exportação dos eventos de bloco: UDP, TCP e syslog |
| `show cgnat identity` |           | quantas identidades de assinante a caixa tem e quando as leu — nunca uma identidade em si |
| `show cgnat history` |           | trilha datada de configuração |
| `show cgnat history verify` |           | confere o encadeamento de hashes da trilha e nomeia a primeira entrada que não bate |
| `show cgnat alg` |           | quais ALGs o dataplane tem ligados, por pool |
| `show cgnat forward` | `[<pool>]` | os encaminhamentos de porta que o dataplane tem |
| `show cgnat ha` | `[peer <arquivo>]` | se esta caixa e o par mapeiam os assinantes do mesmo jeito; sem `peer`, compara com a cópia da configuração do par guardada na caixa |

`show cgnat translation` é o comando que responde uma ordem judicial: dado um IP público, uma porta e um instante, quem era o assinante.

`at <tempo>` pede a resposta para um instante passado, escrito como o `since` do `show log` (`2026-10-05T14:00`, ou `2h` para trás de agora). Só vale onde a resposta é a fórmula — um pool determinístico, fora da reserva —, porque a fórmula vale para qualquer instante; para um bloco BPA ou da reserva a caixa recusa o `at` e diz onde está o passado: o log de blocos dá o endereço interno, e `show pppoe history address <a> at <tempo>` a sessão. Numa caixa com PPPoE, a resposta traz embaixo a sessão PPPoE que tinha aquele endereço interno, agora ou no instante pedido.

`show cgnat` responde pelo dataplane inteiro, NAT44 e NAT64 juntos. Para as perguntas só do NAT64 há `show nat64 pool`, `show nat64 subscriber <endereço-IPv6>` e `show nat64 translation <endereço-público> <porta>`: cada uma recusa o que não é NAT64 e diz qual `show cgnat` responde.

`show cgnat history` é o outro lado disso no modo determinístico — qual configuração estava em vigor naquela data, e quem a colocou lá. `show cgnat history verify` é o que prova que essa trilha não foi alterada depois: é a conferência a rodar antes de entregar uma resposta, e antes de apagar o disco de uma caixa.

### `show cgnat alg` e `show cgnat forward`: o que o dataplane tem, não o que o arquivo diz

As duas respondem uma pergunta diferente da que o `show configuration` responde. O arquivo diz o que foi pedido; estas dizem o que a caixa está fazendo, e as duas coisas se separam em silêncio.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

São os **cinco** ALGs do produto, um por linha, com a descrição que a caixa imprime em inglês. É a tela para "as transferências FTP deste cliente travam": ela diz se o ALG está ligado **no dataplane**, que não é a mesma pergunta que se ele está no arquivo.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

E esta é a primeira coisa a estabelecer quando alguém liga dizendo que o encaminhamento de porta não funciona: se a caixa tem o encaminhamento. Aceita o nome de um pool para filtrar: `show cgnat forward provider-a`.

## `show route` — a tabela que encaminha

| Comando | Mostra |
|---------|--------|
| `show route` | a tabela de encaminhamento do VPP: o que esta caixa realmente faz com um pacote |
| `show route verbose` | a FIB do VPP e a RIB do FRR lado a lado, **marcando onde discordam** |
| `show route <prefixo>` | o mesmo, para um destino |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```


:::warning
`show ip route` responde pela tabela do **FRR**, não pela que encaminha. Numa caixa que está descartando o tráfego, a rota aparece presente e correta ali.

Quando o tráfego não passa e a rota parece certa, `show route verbose` é o comando: ele compara as duas tabelas e diz qual prefixo está numa e não na outra.

:::

Os comandos `show` mais longos têm página própria:

| Página | O que traz |
|--------|------------|
| [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) | as portas, os contadores, o MTU, as VRFs e os papéis de cada interface |
| [show hardware e show version: as placas e as versões](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m) | as placas, o que o kernel reconhece, as versões e os daemons de pé |
| [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) | o restante dos `show` do modo operacional |
| [show log: o que aconteceu na caixa](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) | o registro de eventos, os tipos e como filtrar |

## `show this` — o que há na hierarquia em que estou

Dentro de um bloco de configuração, mostra o que aquele bloco tem e nada acima dele:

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

Repare que `policy` e `mode` aparecem sem você ter digitado. Não é a tela acrescentando nada: são os três campos que todo pool tem por construção — `block-size`, `policy` e `mode` —, e um pool sem eles não existe. Se a tela os omitisse quando estão no valor padrão, ela deixaria de dizer o que o pool está fazendo enquanto o pool continua fazendo. É a mesma razão pela qual `no policy` é recusado.

Dentro de um pool, o bloco sai como se digita ali: `pool residential` e os campos. Em `cgnat`, `show this` mostra o que o nível tem; em `nat`, o bloco inteiro; em `system` e nos níveis abaixo dele, o que aquele nível tem. `show configuration` e `show running-config`, que mostram a caixa inteira, trazem o CGNAT como o bloco `nat` > `cgnat` — pools e ajustes globais, na ordem em que se digita —, o lado de CGNAT de cada interface (`cgnat inside` ou `cgnat outside`) dentro do bloco da própria interface, e as rotas estáticas num bloco `router static`. É também como o `save` grava, então copiar a tela para um arquivo e carregá-lo de volta funciona.

O prompt nomeia onde você está, inclusive qual pool ou qual interface — `[edit interface enp2s0]` — para que a próxima declaração não caia no bloco errado.

## O que a caixa conferiu, e o que ela apenas repassou

O `prismash` conhece parte das sentenças de roteamento e repassa o resto ao roteamento sem ler. As duas coisas apareciam iguais na tela. Agora não:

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

A marca `<- not checked` quer dizer: **esta caixa não tem gramática para esta linha e a entregou ao roteamento exatamente como foi digitada.** Não quer dizer que a linha esteja errada - muita configuração correta de FRR passa por aqui. Quer dizer que quem conferiu foi o roteamento, no `commit`, e não o `prismash`, no prompt.

O que decide a marca é a mesma lista que o `?` oferece naquele bloco. Por isso a **mesma** sentença pode sair marcada num lugar e não sair em outro: `soft-reconfiguration inbound` é conhecida dentro de `address-family` e não é conhecida direto dentro de `router bgp`.

A marcação aparece em `show configuration`, `show running-config` e `show this`. A mais útil é a do `show this`, porque é a que aparece **enquanto você ainda está digitando**, e não depois.

Num bloco que a caixa não modela de jeito nenhum, a marca vem já no cabeçalho - a notícia ali é que nada daquele bloco foi lido:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

A marca é **só de tela**. Ela não entra no arquivo que o `save` grava, não vai para o roteamento no `commit` e não aparece nas revisões de rollback: o arquivo que a caixa lê no boot precisa ser um arquivo que o roteamento aceita. Copiar a tela marcada para um arquivo e carregá-la de volta funciona - a caixa tira a marca e a linha final na leitura.

A linha final só aparece quando há alguma coisa marcada. Um aviso que aparece sempre é um aviso que ninguém lê.

## `show bgp summary`, `show ospf` e `show isis` — a adjacência, e o que dela chegou a encaminhar

São cinco comandos — `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` e `show isis interface` — e o que eles acrescentam ao que o roteamento já responde é a **última linha**: quantos prefixos daquele protocolo estão na tabela que de fato encaminha. Uma rota que o roteamento tem e o dataplane nunca recebeu é invisível em qualquer comando que responda pelo roteamento, e as duas metades ficam com cara de saudáveis olhadas separadamente.

`show bgp summary` traz uma linha por sessão — vizinho, AS, estado, prefixos recebidos e há quanto tempo está de pé —, depois a contagem de sessões estabelecidas e então a mesma última linha sobre a tabela que encaminha. O resto de `show bgp` é repassado ao roteamento sem alteração.

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

Quando alguma não chegou, a linha diz **quantas** e nomeia até cinco:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

### A adjacência que para em Exchange

`show ospf neighbor` é onde a caixa diz uma coisa que o roteamento não diz: uma adjacência que não sai de `Exchange` quase sempre é MTU. O OSPF leva o MTU da interface dentro dos pacotes de descrição da base, e quem recebe descarta os que anunciam um MTU maior que o seu **sem registrar nada, nos dois lados**. É a falha que custa uma tarde em vez de um minuto.

A caixa não tem como saber o MTU do outro lado, mas sabe o que **ela** está anunciando - e é esse o número a comparar. Nesta caixa quem anuncia é a interface do lado do sistema, que começa na MTU da interface do dataplane — 1500 desde a 0.152.1, 9000 numa caixa instalada antes —, então confira os dois lados antes de mais nada.

### `show ospf interface` e `show isis interface`

O que cada protocolo acredita sobre cada interface, ao lado do que o dataplane tem. No IS-IS essa tela responde uma pergunta específica: um circuito `Up` com **zero** vizinhos, e por quê.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

Zero vizinhos num circuito que está `Up` é o sintoma do IS-IS não estar sendo entregue ao sistema: os quadros de IS-IS não andam sobre IP, andam direto sobre o enlace, e precisam ser entregues explicitamente. Sem isso a caixa dá boot, commita limpo, o processo de IS-IS sobe, a configuração lê de volta certa **e a adjacência nunca forma**. A tela diz isso em vez de deixar o operador com um contador.

`show isis adjacency` é a mesma leitura por vizinho, com a mesma última linha sobre a tabela que encaminha.

## `show mpls ldp` e `show mpls table` — os rótulos que a caixa recebeu e dá

Quatro telas respondem "o MPLS está de pé?" sem sair do `prismash`:

| Comando | Responde |
|---------|----------|
| `show mpls ldp neighbor` | as sessões LDP com outros roteadores e o estado de cada uma; `OPERATIONAL` é a sessão de pé |
| `show mpls ldp binding` | para cada prefixo, o rótulo que a caixa deu (`local`) e o que o vizinho deu (`remote`); `imp-null` é o pedido de que o salto anterior retire o rótulo, e `in use` diz se o rótulo foi para a tabela que encaminha |
| `show mpls ldp discovery` | os *hellos*: em quais interfaces o LDP achou um vizinho |
| `show mpls table` | os rótulos que a caixa encaminha, de que protocolo vieram, para onde vão e quais rótulos empilham na saída |

Uma caixa em que o `ldpd` não responde (não há `mpls ldp` configurado) diz que ele **não responde**, e isso é diferente de `no LDP neighbour`: a primeira pergunta de uma é "o LDP está configurado?", a da outra é "por que o vizinho não sobe?".

## `show flowspec` — as regras FlowSpec que os vizinhos mandaram, e o que a caixa fez com cada uma

Lista cada regra BGP FlowSpec (RFC 8955 e 8956) que o `bgpd` guarda: de qual vizinho veio, o que manda fazer, o que casa e o **estado**. A família só existe para um vizinho que a operadora ativou: `address-family ipv4 flowspec` (ou `ipv6 flowspec`) e `neighbor <endereço> activate`.

Receber não é aplicar. Nada é derrubado até a operadora dizer, no `prismash`, de quem aceitar e onde aplicar:

```
flowspec interface vppwan0
flowspec peer 10.0.0.2
flowspec peer 10.0.0.2 maximum-rules 200
flowspec maximum-rules 500
```

`flowspec maximum-rules` é o teto da caixa (1000 se nada for dito), e `flowspec peer <endereço> maximum-rules <n>` é o teto daquele vizinho dentro dele, para um vizinho que manda milhares de regras não ocupar o lugar dos outros. Só conta a regra que está sendo aplicada. As que passam do teto aparecem como `refused`, com o motivo: `more than 200 rules from 10.0.0.2`. Esse limite protege o dataplane, não a memória do `bgpd`.

Para saber o que aconteceu e quando, use `show log kind flowspec`: cada regra aplicada, recusada ou retirada vira um evento, com o vizinho, a regra e o motivo. Mais de 10 regras do mesmo vizinho mudando juntas viram um evento só, com a quantidade.

| Estado | Quer dizer |
|--------|------------|
| `received` | o `bgpd` tem a regra; nenhum `flowspec peer` a aceita, ou nada foi configurado: **não está sendo aplicada** |
| `pending` | a caixa escolheu a regra e o dataplane ainda não confirmou que a tem |
| `enforced` | o dataplane **devolveu** a regra quando a caixa o leu: é derrubada na entrada de cada `flowspec interface` |
| `refused` | a regra foi recusada, e a linha `dataplane` diz por quê, com o nome do que falta |

`enforced` só aparece quando a caixa leu a regra de volta do VPP; a caixa nunca diz "aplicada" porque pretendia aplicar. Hoje o dataplane sabe **derrubar** (`drop`), **limitar a taxa** (`rate-limit`, um policer) e **marcar o DSCP** (`mark`), e casar prefixo de origem e de destino, protocolo, porta (de origem, de destino ou qualquer das duas), tipo e código ICMP, e *um* bit de flag TCP, cada componente com **um** operando. A regra com mais de um operando num componente (`= 53 , = 80`) é recusada, porque o FRR imprime o "e" e o "ou" do mesmo jeito e a caixa não adivinha. O que o ACL não diz — tamanho de pacote, DSCP, tipo de fragmento e faixas de porta, tamanho, tipo e código — o classificador de entrada do VPP diz (até 64 sessões por regra; acima disso a regra é recusada, nunca aproximada), para IPv4 sem opções e para IPv6, sempre sem tag de VLAN. No IPv6 ele também casa o rótulo de fluxo (*flow label*); um pacote com cabeçalho de extensão, fora o de fragmento, não casa com regra de protocolo ou porta. Uma regra de porta sem protocolo vale para TCP e UDP. A taxa e a marcação são um policer do VPP, ligado por um classificador de entrada: a taxa deixa passar o que cabe e derruba o excedente (uma rajada de um décimo de segundo, nunca menos de 3000 bytes); a marcação reescreve o DSCP e não limita nada. As regras de tamanho, DSCP, fragmento, faixa, taxa, marcação e redirecionamento só valem em porta Ethernet comum: em subinterface, túnel ou loopback são recusadas. Se o `traffic-steering` já usa a mesma interface, o redirecionamento fica `pending`, com o motivo. Uma regra com duas dessas ações juntas, ou com amostragem, é recusada. O redirecionamento para uma VRF manda o tráfego ser roteado pela VRF que declara `rt redirect import <rt>` em `router bgp <AS> vrf <nome>`, `address-family ipv4 unicast`; se nenhuma ou mais de uma declarar, a regra é recusada. Redirecionamento para um IP e redirecionamento de regra IPv6 são recusados, cada um por nome. Embaixo de cada regra aplicada aparece quanto ela já casou: `matched <n> packets, <n> bytes; dropped <n>`, atualizado a cada 10 segundos, sem parar o tráfego; só o redirecionamento não é contado. Antes de aplicar, a caixa confere se aquele vizinho **pode** falar daquele destino (RFC 8955 e 9117): ele precisa ser quem anuncia a rota desse destino, ou a regra precisa ter nascido dentro da sua rede (iBGP, AS path vazio). O que não passa aparece como `refused`, com o motivo. Se o seu sistema de mitigação está em outro AS, ele não anuncia essas rotas: use `flowspec peer <endereço> validation off` só para ele. Quando dois vizinhos aceitos anunciam a mesma regra, vale a ação do melhor caminho do BGP. Uma regra cujo destino **é** um endereço da própria caixa é recusada; uma cujo prefixo apenas **contém** um (o gateway da rede atacada, por exemplo) é aplicada com esse endereço liberado antes do `drop` (ou do policer), para não derrubar o BGP nem o acesso de gerência. Isso vale para as regras do classificador também: até a 0.162.6 elas não tinham essa proteção.

A regra sai do dataplane em até uma volta do vigia (10 s) depois que o vizinho a retira ou que a sessão cai. Uma caixa em que o `bgpd` não responde diz que **não responde**, e isso é diferente de `no FlowSpec rule received`. Limite honesto: uma regra que o próprio `bgpd` não consegue ler (por exemplo um operando `!=` numa porta) faz o FRR 10.7.1 derrubar a sessão do vizinho com um erro de UPDATE; isso é do FRR, e a caixa não consegue evitar.

## `show mpls traffic-eng tunnel` — os caminhos RSVP-TE de que a caixa faz parte

Lista cada LSP (caminho comutado por rótulo) que o serviço RSVP-TE da caixa tem, como **ingress** (a ponta que o abriu), **transit** (um meio de caminho) ou **egress** (a outra ponta). Os túneis são configurados com `mpls traffic-eng` e saem do `commit` já sinalizados.

| Coluna | O que diz |
|--------|-----------|
| `name` | o nome do túnel; só a ponta que o abriu o conhece |
| `role` | `ingress`, `transit` ou `egress` |
| `state` | `up` quando o Resv chegou e o caminho tem rótulos; `down` antes |
| `to`   | o destino do túnel |
| `in`, `out` | o rótulo anunciado a montante e o recebido a jusante; `pop` é o rótulo implícito nulo, em que o salto anterior ao fim retira o rótulo, e `-` é a ponta que não tem aquele lado |
| `next` | o vizinho para onde a Path segue |

Sem nenhum caminho, a caixa diz `no label switched path`. A tela vem do estado do próprio serviço: um túnel que o `commit` aceitou mas que ainda não subiu aparece como `down`, e um que não aparece é um que o serviço não recebeu.

## Filtrando a saída com `|`

Qualquer `show` aceita filtros depois de uma barra vertical, e eles podem ser encadeados:

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

| Filtro | O que faz |
|--------|-----------|
| `include <texto>` | mantém as linhas que contêm o texto |
| `match <texto>` | o mesmo que `include`, para quem digita assim |
| `exclude <texto>` | descarta as linhas que contêm o texto |
| `section <texto>` | mantém o bloco que a linha casada abre, até a próxima linha que começa na coluna 0 |
| `count` | quantas linhas, em vez das linhas |
| `first <n>` | as primeiras n linhas |
| `last <n>` | as últimas n linhas |
| `no-more` | tudo de uma vez, sem parar no `--More--` |

O argumento pode ter espaços: `include mode deterministic` procura essas duas palavras juntas. Um par de aspas **em volta do argumento inteiro** é retirado antes da busca — `section "interface Gi"` procura `interface Gi` —, porque é assim que um pipe se escreve em qualquer shell e ninguém digitaria diferente. Uma aspa no meio do texto continua sendo um caractere procurado.

Um filtro que a caixa não conhece é **recusado**, com a lista do que existe — não ignorado. Ignorar responderia a pergunta que ninguém fez, sem nada na tela dizendo que foi isso que aconteceu. `first` e `last` sem número, ou com algo que não é número, também são recusados (`needs a number, not 'x'`).

## Saída maior que a tela: `--More--`

Numa sessão interativa, um `show` cuja saída passa da altura da tela para no `--More--`, com a linha `--More-- (space: next page, enter: next line, q: stop)`. A paginação é automática: não existe um filtro `| more` para pedi-la, e digitá-lo é recusado como qualquer filtro que a caixa não conhece.

| Tecla | O que faz |
|-------|-----------|
| espaço (ou qualquer outra tecla) | a próxima tela |
| Enter | a próxima linha |
| `q` ou Ctrl-C | para aqui; o resto não é mostrado e a sessão continua |

`| no-more` desliga a paginação para um comando: `show running-config | no-more`. Os filtros continuam valendo e a paginação vale para o que sobra deles, então `show running-config | include interface` só para se o resultado filtrado não couber.

**Não pagina**: `prismash -c`, `ssh <conta>@<caixa> "<comando>"` e qualquer saída que não vai para um terminal. Um script nunca fica esperando uma tecla.

O paginador é da própria VTY, e não o `more` ou o `less` do sistema. Os dois têm um atalho para abrir um shell (`!comando`), e entregar a saída a um deles daria shell a uma conta somente-leitura, que é justamente o que a caixa não dá.

`section` serve à forma desta configuração: um bloco é uma linha na coluna 0 mais tudo que está indentado embaixo dela. É como se pede a configuração de uma interface, ou de um pool, sem ler a caixa inteira.


:::info
**O filtro roda sobre o texto que o comando já produziu, depois das ocultações.** É isso que faz `show running-config | include password` ser seguro: o que o filtro enxerga é `<set, not shown>`, a mesma linha que você veria sem filtro nenhum. Nenhum filtro alcança o valor por trás dela.

A barra vertical só é filtro depois de um `show`. Numa declaração de configuração ela é um caractere de expressão regular ou de descrição — uma lista de AS-path é cheia delas — e tratá-la como filtro cortaria uma política em silêncio.

:::

## O que olhar primeiro

| Sintoma | Comando |
|---------|---------|
| "assinante sem internet" | `show cgnat subscriber <ip-interno>` |
| "pacotes sumindo" | `show cgnat drops` |
| "a rota está lá e o tráfego não passa" | `show route verbose` |
| "de quem era esse IP:porta?" | `show cgnat translation <ip> <porta>` |
| "o pool vai encher?" | `show cgnat top` |
| "o coletor está recebendo?" | `show cgnat logging` |
| "o que mudou aqui?" | `show cgnat history` |
| "o que eu estou prestes a aplicar?" | `show configuration compare` |
| "essa porta caiu ou alguém deu shutdown?" | `show interface terse` |
| "para que serve essa porta?" | `show interface description` |
| "o dataplane não tem interface nenhuma" | `show hardware` |
| "o enlace está cheio?" | `show interface utilization <nome>` |
| "quanta luz está chegando? erros de CRC?" | `show interface <nome> transceiver` |
| "a sessão BFD caiu?" | `show bfd peers` |
| "o que aconteceu nesta caixa?" | `show log` |

## Como ler a resposta de `show cgnat translation`

Este é o comando que responde uma ordem judicial, e a resposta dele **diz quanto vale como prova**. Não são a mesma coisa:

```mermaid
flowchart TD
    T["show cgnat translation<br/>&lt;ip-público&gt; &lt;porta&gt;"] --> Q{"A resposta traz…"}
    Q -->|"FORMULA<br/>past or present"| A["Determinístico.<br/>A conta é estável, logo vale<br/>para um instante passado —<br/>junto com show cgnat history."]
    Q -->|"BPA ou DETERMINISTIC RESERVE<br/>NOW ONLY"| B["BPA, ou bloco da reserva.<br/>Descreve o AGORA.<br/>O passado está nos registros<br/>IPFIX que foram ao coletor."]
```

Uma resposta de bloco BPA ou da reserva **nunca** afirma `FORMULA`. Essa recusa é deliberada: tratar uma alocação sob demanda como se fosse aritmética estável seria apresentar como prova algo que não sustenta a afirmação.

## O que cada resposta traz

| Comando | Na resposta você encontra |
|---------|---------------------------|
| `show cgnat subscriber <ip>` | o endereço público, a faixa de portas e `sessions N` |
| `show cgnat subscriber` de um IP fora dos pools | `not inside any configured pool` — é resposta, não erro |
| `show cgnat translation` | o assinante, mais `FORMULA`/`past or present`, ou `BPA` (ou `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | os assinantes mais carregados, com as portas que seguram (ex.: `3/512`) |
| `show cgnat drops` | seção *packets that did not get through* com o motivo, por exemplo `no pool for source address` |


:::info
`**show cgnat drops**` **não mistura sucesso com falha.** Pacotes traduzidos aparecem sob o próprio cabeçalho, fora da seção de descartes. O VPP conta as duas coisas como se fossem iguais; durante um incidente elas não são.

:::

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — estes comandos aplicados a um problema real
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o que responde pelo passado
