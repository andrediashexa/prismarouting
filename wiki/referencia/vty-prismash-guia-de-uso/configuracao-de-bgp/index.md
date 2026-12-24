# Configuração de BGP

Como configurar sessões BGP pelo `prismash`: vizinhos, peer groups, famílias de endereço e o que o equipamento recusa antes de mandar para o roteamento. Para quem está subindo um trânsito, um peering ou anunciando os prefixos públicos do CGNAT.

Entra-se no BGP a partir do modo de configuração:

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` ou TAB listam o que vale ali dentro. Dentro de uma família de endereço, listam outro conjunto — são gramáticas diferentes, porque a mesma palavra significa coisas diferentes nos dois lugares.

# Uma sessão do começo ao fim

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```

`remote-as` é o que cria a sessão: sem ele o FRR recusa qualquer outra sentença daquele vizinho, e o equipamento recusa antes, dizendo qual vizinho está faltando.

`activate` é o que faz a sessão **carregar** aquela família. Uma sessão que sobe e não carrega nada é uma sessão Established e muda.

# O que o bloco `router bgp` entende

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `bgp router-id` | `<A.B.C.D>` | o identificador desta caixa no BGP |
| `bgp log-neighbor-changes` |           | registra toda mudança de estado de sessão |
| `bgp graceful-shutdown` |           | escoa o tráfego antes de uma manutenção (RFC 8326; seção própria abaixo) |
| `bgp default ipv4-unicast` |           | ativa IPv4 unicast em todo vizinho sem precisar de `activate` |
| `bgp bestpath as-path multipath-relax` |           | trata como iguais caminhos de mesmo comprimento vindos de AS diferentes |
| `neighbor <vizinho> ...` |           | uma sessão; a tabela seguinte |
| `address-family ipv4 unicast` ou `ipv6 unicast` |           | entra na família de endereço; sai-se com `exit-address-family` ou `exit` |
| `network` | `<prefixo> [policy <política>]` | um prefixo que esta caixa origina; só é anunciado se estiver na tabela de rotas |
| `aggregate-address` | `<prefixo> [summary-only] [policy <política>] [suppress-policy <política>]` | uma rota que resume as mais específicas que ela cobre |
| `table-policy` | `<política>` | quais das melhores rotas do BGP vão para a tabela de encaminhamento |
| `redistribute` | `connected`, `static`, `ospf` ou `isis` | injeta no BGP rotas de outra origem |

No nível de `address-family` valem `neighbor` (a lista por família, abaixo), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` e as saídas `exit-address-family` e `exit`. As formas com política, e o `vrf-import` entre VRFs, estão em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).

# O que um vizinho entende

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `remote-as` | `<1-4294967295>`, `internal` ou `external` | o AS do outro lado; é isto que cria a sessão. `internal` é o seu próprio AS, `external` qualquer outro |
| `description` | `<texto>` | para que serve a sessão, para quem ler depois |
| `password` | `<texto>` | senha MD5 da sessão; nunca é impressa de volta |
| `update-source` | `<endereço>` ou `<interface>` | de onde a sessão sai |
| `ebgp-multihop` | `<1-255>` | saltos até um vizinho que não está numa rede conectada |
| `timers` | `<keepalive> <hold>` | temporizadores da sessão |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | derruba a sessão acima desse número de prefixos |
| `next-hop-self` |           | anuncia esta caixa como próximo salto |
| `bfd`   | `[profile <nome>]` | acompanha a sessão por BFD, para a falha ser de milissegundos e não de minutos; com `profile`, nos tempos daquele perfil (veja [BFD](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m), seção BFD) |
| `shutdown` |           | segura a sessão derrubada, mantendo a configuração |
| `peer-group` | `<nome>`  | põe o vizinho num peer group |
| `capability extended-nexthop` |           | rotas IPv4 por cima de uma sessão IPv6; é o que uma sessão sem endereço no enlace usa |

Dentro de `address-family`, o mesmo vizinho entende `activate`, `route-map`, `prefix-list`, `soft-reconfiguration inbound`, `remove-private-AS`, `default-originate`, `advertise`, `maximum-prefix` e `next-hop-self`. Os dois últimos aparecem nas duas listas de propósito: valem por família, e o roteamento aceita os dois lugares. `default-originate policy <política>` e `advertise` estão em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE); na configuração em vigor o `advertise` aparece como `advertise-map`, a forma em que o roteamento o guarda.

Essa tabela é o que o `prismash` **confere**. O BGP do roteamento entende muito mais do que isso, e o que não está aqui é repassado sem leitura - o que é legítimo, e é por isso que sai marcado com `<- not checked` no `show this` e no `show configuration`. Vale reparar que `soft-reconfiguration inbound` está na lista da família de endereço e não na lista de cima: digitada direto dentro de `router bgp`, ela sai marcada.

# Sessão sem endereço no enlace (BGP unnumbered)

Um trânsito ou um peering com um vizinho diretamente conectado não precisa de um /30 no enlace. A sessão sobe pelo endereço de enlace local que os dois lados já têm, e o vizinho é a **interface**:

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

`remote-as` vai na mesma linha, e aceita `external`, `internal` ou o número do AS. `external` é o caso comum: qualquer AS diferente do seu serve, o que é exatamente o que se quer num enlace ponto a ponto onde o outro lado é quem diz quem é.

A forma com peer group é a mesma:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

O nome ali é o nome pelo qual **o roteamento** conhece a interface — o mesmo que vale em `passive-interface` e nas estrofes de OSPF e IS-IS. Uma interface do `linux_cp` atende por mais de um nome, e quem escrever o nome do dataplane recebe um aviso dizendo qual é o outro:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

Repare na ordem: **o motivo vem primeiro e a sentença recusada vem por último, numa linha só dela**. Não é estilo. A sentença é o que você vai procurar no `show configuration` e digitar de novo, então ela tem de sair inteira e num pedaço só; o motivo é para ler, então ele é quebrado na largura do console. Com os dois na mesma linha, um nome de route-map comprido ou um vizinho IPv6 punham a linha entre 104 e 264 colunas, e o que se perdia na dobra era metade de cada um.


:::warning
O enlace precisa carregar os anúncios de roteador do vizinho (router advertisement) para que o roteamento descubra o endereço de enlace local do outro lado. É assim que uma sessão sem endereço encontra com quem falar; sem isso a sessão fica em Idle com AS 0, mesmo com a configuração inteira certa. Confira com `show bgp summary`.

Deste lado não há nada a habilitar: o que chega pela interface é entregue ao roteamento. Se a sessão ficar em Idle com AS 0, o que falta está do outro lado ou no caminho - um vizinho que não anuncia, ou um enlace que não entrega o multicast de enlace local. `show bgp neighbors <interface>` mostra o endereço aprendido quando ele chega, e `(unspec)` enquanto não chegou.

:::

# Peer groups

Quarenta peerings não são quarenta estrofes. Declara-se o grupo, dá-se o AS a ele, e os membros herdam:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```

Ao completar `neighbor` com TAB, o equipamento mostra os vizinhos que existem com o AS do outro lado ao lado, e marca quais nomes são grupos — um grupo não é um roteador, e procurar por ele como se fosse custa tempo.

## Tirar um vizinho

`no neighbor <vizinho>` tira o vizinho inteiro: as sentenças dele em cada família de endereço primeiro, e o `remote-as` e a participação num peer group por último, num commit só. Um peer group que algum membro ainda cita é recusado, com os membros: o roteamento levaria os membros junto com o grupo. Também é recusado um grupo que uma faixa de escuta ainda cita (abaixo), com a faixa. O `no` vale no bloco em que é digitado - o mesmo endereço no `router bgp 65000` e no `router bgp 65000 vrf red` são dois vizinhos.

## Aceitar vizinhos de uma faixa

Um hub com uma sessão por filial precisaria de um `neighbor` por filial, digitado no hub a cada filial nova. Uma **faixa de escuta** (*listen range*) inverte isso: o hub aceita a sessão aberta **a partir de** qualquer endereço de um prefixo, e essa sessão vira membro de um peer group - leva o AS, o BFD, os timers e a política do grupo.

```
router bgp 4200000001
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  neighbor SPOKES maximum-prefix 100
  exit-address-family
 exit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `bgp listen range <prefixo> peer-group <grupo>` | aceita sessões de qualquer endereço do prefixo, como membros do grupo; IPv4 ou IPv6; pode repetir | nenhum |
| `bgp listen limit <1-65535>` | o máximo de sessões que todas as faixas juntas podem ter; a seguinte é recusada | 100    |

`remote-as external` no grupo aceita o AS que a filial anunciar, desde que não seja o desta caixa. O hub nunca abre essas sessões: cada filial configura o hub como um vizinho comum. O TAB completa o nome do grupo depois de `peer-group`.

O `commit check` recusa, antes de tocar no roteamento:

* uma faixa cujo grupo não foi declarado, ou não tem `remote-as` - as sessões tiram o AS dele;
* um prefixo com bits de host, como `10.9.9.1/24` - o roteamento guardaria `10.9.9.0/24`, e a caixa diz para escrever assim;
* duas faixas do mesmo router que se sobrepõem - um endereço pertence a uma faixa só.

No `show bgp summary`, uma sessão aceita de uma faixa vem marcada com `*`, e uma última linha conta essas sessões contra o limite (veja *Operar a sessão*).

# BGP numa VRF

Uma VRF de cliente tem o próprio BGP, em `router bgp <AS> vrf <nome>`, com os mesmos vizinhos, famílias e políticas do bloco principal. A VRF precisa existir no Linux: `vrf <nome> table <n>` cria o dispositivo dela na mesma tabela do `vrf <n>` das interfaces que estão nela ([Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)):

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```

O AS local é o do bloco: o mesmo AS vizinho pode ser eBGP num bloco e iBGP em outro, e o aviso de `maximum-prefix` (abaixo) segue isso. As rotas passam de uma VRF para outra com `vrf-import`, por uma política; veja [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE). Os nomes que começam por `prisma-` são das VRFs da própria caixa: `vrf <nome> table` os recusa, e nenhuma rota entra nelas ou sai delas por `vrf-import`.

A política e a operação da sessão têm página própria:

| Página | O que traz |
|--------|------------|
| [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) | `policy-options` no BGP, as recusas e os avisos |
| [BGP: validação de origem (RPKI) e operar a sessão](/s/wiki/doc/bgp-validacao-de-origem-rpki-e-operar-a-sessao-ffzE1SG8ip) | RPKI e os comandos para operar uma sessão |

# A senha

`neighbor <endereço> password <senha>` é o segredo em si, não um hash dele, e ele abre a sessão **no outro roteador** também. Por isso ele não é impresso de volta:

```
 neighbor 200.150.0.2 password <set, not shown>
```

Vale tanto em `show running-config` quanto em `show this` dentro do bloco. Isso é só a exibição: a configuração salva e as revisões de rollback guardam o valor real, senão um rollback não conseguiria restaurar a sessão — e é por isso que esses arquivos não são legíveis por qualquer um.

# Como conferir

* `show running-config` mostra a estrofe BGP como o equipamento a lê de volta, com a senha omitida;
* `show this` dentro do bloco mostra só o que está naquele nível;
* `show bgp summary` mostra as sessões e quantos prefixos cada uma trouxe;
* `show route` mostra o que **encaminha** — uma rota que o BGP aprendeu e não está aí não move pacote nenhum.

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — prefix-lists, políticas e o prefixo público de um pool
* [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — tudo o que `policy-options` aceita, e onde uma política se aplica
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como uma mudança é aplicada e desfeita
* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — um desenho completo com faixas de escuta, BFD, dois hubs e a política que separa o overlay
