# Roteamento, SSH, usuários e SNMP

Tudo que não é CGNAT: rotas estáticas, OSPF e IS-IS, política de roteamento, a placa do dataplane, DNS, SSH, contas e SNMP — cada declaração com o argumento e o efeito. Todas essas mudanças exigem a capacidade de **administrador** (`prisma-admin` ou root).

# Roteamento (FRR)

```
router static
router bgp <AS>
router ospf [vrf <nome>]
router ospf6
router isis <nome>
```

Tudo que roteia fica debaixo de `router`: os protocolos, e também as rotas que ninguém aprende — as estáticas. Os protocolos são do FRR. Dentro de cada bloco, `?` e TAB oferecem as declarações que esta VTY modela (as tabelas abaixo); o resto da sintaxe do FRR também é aceito, e cada linha é conferida pelo próprio FRR na hora em que é digitada — uma linha que ele não aceita é recusada no prompt, com a resposta dele, e nada é guardado. O BGP tem página própria: [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).

`router ospf` e `router ospf6` são **instâncias separadas**, não duas metades da mesma coisa: a primeira carrega IPv4, a segunda carrega IPv6, e uma caixa pode rodar as duas ao mesmo tempo. Elas também não ligam a interface do mesmo jeito. O OSPFv2 aceita `network <prefixo> area <área>` dentro do bloco; o OSPFv3 não tem `network` nenhum - quem coloca a interface na área é `ipv6 ospf6 area <área>` dentro do bloco `interface`:

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```

Se você digitar só o `router ospf6` e esperar que ele encontre as interfaces sozinho, a configuração é aceita e nenhuma adjacência sobe: falta a linha na interface.

## O que o bloco `router ospf` oferece

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ospf router-id` | `<A.B.C.D>` | o identificador desta caixa no OSPF |
| `network` | `<A.B.C.D/M> area <área>` | roda OSPF nas interfaces que esse prefixo cobre |
| `area`  | `<área> ...` | ajustes de uma área, na sintaxe do FRR |
| `passive-interface` | `<interface>` | roda OSPF na interface sem mandar hello — o que toda porta voltada a assinante deve ser. O FRR guarda isso como `ip ospf passive` no bloco da interface |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nome>\|policy <política>]` | anuncia `0.0.0.0/0`; com `policy`, enquanto houver uma rota que a política aceita ([Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE)) |
| `export` | `<política>` | exporta para o OSPF o que uma política de `policy-options` aceitar; o que nenhum termo aceita **não** é exportado |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <nome>]` | injeta rotas de outra origem. `bgp` numa caixa de borda é uma tabela inteira dentro do IGP: dê a ele uma route-map |
| `auto-cost reference-bandwidth` | `<1-4294967>` | em Mbit/s. Sem isso, todo enlace de 100 Mbit/s para cima custa 1, e numa caixa de 10G não há escolha de caminho |
| `maximum-paths` | `<1-256>` | quantos caminhos de mesmo custo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada mudança de adjacência |
| `timers throttle spf` | `<atraso> <espera-inicial> <espera-máxima>` | em milissegundos |
| `distance` | `<1-255>` | distância administrativa |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | um vizinho numa rede não-broadcast |

## O que o bloco `router ospf6` oferece

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ospf6 router-id` | `<A.B.C.D>` | o identificador desta caixa no OSPFv3; tem forma de endereço IPv4 e não é um endereço |
| `area`  | `<área> ...` | ajustes de uma área |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <nome>]` | injeta rotas de outra origem |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nome>]` | anuncia `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | como no OSPF |
| `maximum-paths` | `<1-256>` | quantos caminhos de mesmo custo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada mudança de adjacência |
| `timers throttle spf` | `<atraso> <espera-inicial> <espera-máxima>` | em milissegundos |
| `distance` | `<1-255>` | distância administrativa |

Não há `network` nem `export` no OSPFv3: a interface entra pela linha `ipv6 ospf6 area` no bloco dela.

## O que o bloco `router isis <nome>` oferece

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | o endereço NSAP desta caixa; sem ele a instância não sobe |
| `is-type` | `level-1\|level-2-only\|level-1-2` | de quais níveis a caixa participa; o núcleo de um provedor costuma rodar `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` para em 63 e não expressa uma topologia de 10G para cima; `transition` manda os dois durante uma migração |
| `topology ipv6-unicast` |           | um SPF separado para IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | diz a todos para não transitarem por esta caixa; ver a drenagem abaixo |
| `export` | `<política>` | exporta para o IS-IS o que uma política aceitar; o que nenhum termo aceita não é exportado |
| `redistribute ipv4\|ipv6` | `<origem> level-1\|level-2 [metric <n>] [route-map <nome>]` | injeta rotas de outra origem |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <nome>\|policy <política>]` | anuncia uma rota default |
| `domain-password` | `[clear\|md5] <senha>` | autenticação de nível 2; nunca é mostrada de volta |
| `area-password` | `[clear\|md5] <senha>` | autenticação de nível 1; nunca é mostrada de volta |
| `log-adjacency-changes` |           | registra cada mudança de adjacência |
| `lsp-mtu` | `<128-4352>` | o maior LSP que a caixa gera; maior que a menor MTU das interfaces, eles não saem |
| `lsp-gen-interval` | `<1-120>` | segundos entre regenerações de LSP |
| `spf-interval` | `<1-120>` | segundos entre execuções do SPF |
| `max-lsp-lifetime` | `<350-65535>` | segundos que um LSP vale |

As declarações de OSPF e IS-IS que vão **na interface** (`ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`) estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

`export <política>` recusa uma política que dependa do que só uma rota BGP carrega — comunidade, AS-path, local-preference, prepend, próximo salto —, em vez de ignorá-lo em silêncio. As políticas são escritas em `policy-options`, descrito em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE); `test policy <política> <prefixo>` diz o que ela faz com uma rota antes de ser aplicada.

## Rotas estáticas: o bloco `router static`

Uma rota estática não precisa de protocolo nenhum e é a primeira coisa que se configura numa caixa nova:

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```

Dentro do bloco:

| Comando | O que faz |
|---------|-----------|
| `<prefixo> next-hop <próximo-salto\|interface\|blackhole\|Null0\|reject>` | uma rota estática |
| `... distance <1-255>` | a distância administrativa; sem ela vale a do roteamento |
| `... tag <1-4294967295>` | uma marca numérica, que uma política de redistribuição pode casar |
| `... bfd [multi-hop] [source <endereço>] [profile <nome>]` | a rota sai da tabela enquanto a sessão BFD até o próximo salto estiver caída (veja a seção BFD, abaixo) |
| `... description <texto>` | um texto seu sobre a rota, até 63 caracteres; vai sempre por último |
| `no <prefixo> next-hop <próximo-salto>` | remove a rota, com o que ela tiver de distância, tag e descrição |
| `exit`  | sai do bloco |

`distance` e `tag` podem vir em qualquer ordem. **Uma rota é o prefixo e o próximo salto:** digitar o mesmo par de novo muda aquela rota, não cria uma segunda ao lado. Para mudar só a descrição, digite a rota inteira de novo com a descrição nova.

**A família sai do prefixo.** Prefixo com dois-pontos é IPv6 e não pode ser outra coisa, então não existe um comando para cada família. Pedir a família outra vez seria pedir ao operador a chance de se contradizer.

**A descrição fica guardada na própria caixa**, porque o roteamento não tem onde guardá-la. Ela aparece em `show configuration` e `show running-config` junto da rota, entra no `commit` e no `rollback` como qualquer outra mudança, e some sozinha se a rota deixar de existir.


:::warning
**A forma** `**route <prefixo> <próximo-salto>**` **dentro do bloco não existe mais.** Ela é recusada no prompt e também num arquivo salvo. Uma caixa cujo arquivo salvo ainda tem essa forma recusa o arquivo inteiro no boot e sobe sem configuração nenhuma. Numa caixa que tem rota estática, rode `save` depois de atualizar e antes de reiniciar: ele grava as rotas em vigor já na forma nova. [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) explica.

:::

`commit check` recusa um próximo salto que não está em nenhuma rede conectada:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

Aceita, essa rota ficaria no FRR e nunca chegaria à tabela de encaminhamento.

Repare que a recusa nomeia a rota **no bloco em que ela está** - `router static / 10.55.0.0/16 next-hop ...` - e não como uma linha solta. É assim mesmo quando a rota foi digitada no topo, na grafia do roteamento, `ip route ...`: a caixa mostra onde a rota mora na configuração, que é onde você vai editá-la. Uma estática dentro de uma VRF não tem grafia de topo nenhuma para procurar, e é por isso que o bloco aparece.

`**router static**` **é a tabela principal.** As rotas estáticas de uma VRF ficam no bloco `vrf <nome>` do roteamento, na grafia dele - `ip route <prefixo> <próximo-salto>` ou `ipv6 route ...` -, e o bloco fecha com `exit` ou `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

O `commit check` confere o próximo salto na tabela **daquela VRF**, não na principal: um próximo salto que só existe na principal é recusado ali, e um que só existe na VRF é aceito. Uma VRF que o roteamento ainda não tem ativa - sem o `vrf <nome> table <n>` que cria o dispositivo dela no Linux - não tem tabela contra a qual conferir; a caixa diz que aquelas rotas não foram conferidas, e não recusa.

## BFD: a queda do vizinho em milissegundos

O BGP só percebe que o vizinho morreu quando o hold time acaba - 90 segundos por padrão - e uma rota estática nunca percebe: ela continua apontando para um próximo salto que parou de encaminhar. O caso que importa é o vizinho que **para de responder com o enlace de pé** - um switch no meio que perdeu a VLAN, uma placa travada -, porque aí nenhuma interface cai para avisar ninguém. O BFD troca pacotes pequenos com o vizinho em intervalos de milissegundos e derruba a sessão quando eles param de chegar.

```
configure
 bfd
  profile rapido
   receive-interval 100
   transmit-interval 100
   detect-multiplier 3
  exit
  peer 10.0.0.2 interface enp1s0
   profile rapido
  exit
 exit
 router bgp 65000
  neighbor 10.0.0.2 bfd profile rapido
 exit
 router static
  203.0.113.0/24 next-hop 10.0.0.2 bfd profile rapido
 exit
 commit
```

Com 100 ms e multiplicador 3, a sessão cai depois de 300 ms sem pacote. Medido no laboratório, com o vizinho mudo e o enlace de pé: o BFD viu a queda em 252 ms, a rota estática saiu da tabela de encaminhamento em 252 ms e a rota aprendida por BGP em 325 ms - com o hold time do BGP em 30 segundos. Sem o BFD, nenhuma das duas saiu em 12 segundos.

Dentro de `bfd`:

| Comando | O que faz |
|---------|-----------|
| `peer <endereço> [multihop] [local-address <endereço>] [interface <interface>] [vrf <nome>]` | uma sessão com um vizinho; entra no bloco dela |
| `profile <nome>` | um conjunto de tempos com nome, que sessões e protocolos usam; entra no bloco dele |
| `exit`  | sai do bloco |

Dentro de um `peer` ou de um `profile`:

| Comando | O que faz |
|---------|-----------|
| `detect-multiplier <2-255>` | quantos pacotes perdidos até a sessão cair (padrão 3) |
| `receive-interval <10-4294967>` | o intervalo mais lento em que esta caixa quer receber, em ms (padrão 300) |
| `transmit-interval <10-4294967>` | o intervalo mais rápido em que esta caixa envia, em ms (padrão 300) |
| `echo-mode` | manda pacotes de eco que o vizinho devolve; só IPv4, a não ser que o vizinho também seja FRR |
| `echo receive-interval` e `echo transmit-interval` | os intervalos do eco, em ms (padrão 50) |
| `passive-mode` | espera o vizinho falar primeiro |
| `minimum-ttl <1-254>` | só multihop: o menor TTL aceito (padrão 254) |
| `shutdown` | segura a sessão derrubada, mantendo a configuração |
| `profile <nome>` | só dentro de um `peer`: a sessão usa os tempos daquele perfil; o que for configurado na própria sessão vale por cima |

O mesmo `profile <nome>` quer dizer duas coisas: no nível do `bfd` ele **cria** o perfil, dentro de um `peer` ele **usa** o perfil. O prompt mostra onde você está.

Quem pede a sessão é o protocolo: `neighbor <endereço> bfd [profile <nome>]` no BGP ([Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ)), e `bfd` depois do próximo salto numa rota estática. Um `peer` no bloco `bfd` serve para dar à sessão tempos próprios, e para ela existir mesmo sem nenhum protocolo pedindo.

Para ver:

* `show bfd peers` - duas linhas por sessão: onde ela roda (salto único ou multihop, a interface, a origem, o perfil, e se foi pedida por um protocolo), e depois o estado, há quanto tempo, o intervalo, em quanto tempo ela cai, o diagnóstico quando há um e quantas vezes caiu.
* `show bfd peer <endereço>` - cada sessão com aquele vizinho em detalhe: os tempos desta caixa e os do vizinho, o tempo de detecção, o eco, os pacotes que entraram e saíram, e quantas vezes subiu e caiu.

No OSPF, no OSPFv3 e no IS-IS o BFD vai na interface, com ou sem perfil: `ip ospf bfd`, `ip ospf bfd profile <nome>` (e `ipv6 ospf6 bfd ...`, `isis bfd ...`). A caixa escreve a linha `bfd` sozinha antes da do perfil, porque o FRR recusa o perfil sem ela.

As sessões também saem pela API, campo a campo e com um aviso a cada mudança de estado, e pelo SNMP, na BFD-STD-MIB (RFC 7331), que o agente da própria caixa responde. Uma sessão que cai ou volta gera os avisos `bfdSessDown` e `bfdSessUp` da própria MIB (desde a 0.152.3), para cada `snmp trap-host` configurado; veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

A configuração do BFD também é lida e escrita campo a campo pela API: as sessões e os perfis do bloco `bfd`, o perfil de BFD de um vizinho BGP e o BFD de uma rota estática. Uma sessão é identificada pelo endereço, pelo multihop, pelo endereço local, pela interface e pela VRF, como o FRR a identifica; remover uma sessão, um perfil ou o bloco inteiro remove tudo o que está dentro deles.


:::warning
**Numa caixa atualizada por uma versão de correção, o BFD só funciona depois do reboot.** Quem roda as sessões é o `bfdd`, e ele é ligado pelo contêiner de roteamento quando esse contêiner sobe na versão nova - o que, numa atualização de correção, acontece no próximo reboot. Até lá o `commit` recusa qualquer configuração com `bfd`, dizendo que o `bfdd` não está rodando e que o reboot o liga. É de propósito: sem o `bfdd`, o BGP e a rota estática aceitam a palavra `bfd` e nenhuma sessão é criada - o vizinho ficaria vigiado por ninguém.

:::

## Ver a tabela: `show route`, não `show ip route`

Três tabelas guardam rotas nesta caixa e só uma encaminha pacote:

```mermaid
flowchart LR
    RIB["RIB do FRR<br/>o que o FRR decidiu"] --> K["FIB do kernel<br/>o que o FRR instalou"]
    K -->|"netlink / linux_nl"| VFIB["FIB do VPP<br/>o que encaminha"]
```

| Comando | Responde a partir de | Use quando |
|---------|----------------------|------------|
| `show route` | **FIB do VPP**       | é a pergunta normal: o que esta caixa encaminha |
| `show route verbose` | as duas, comparadas  | o tráfego não passa e a rota "está lá" |
| `show route <prefixo>` | as duas, para um destino | investigar um destino específico |
| `show ip route` | RIB do FRR (repassado ao `vtysh`) | conferir o que o FRR decidiu, não o que a caixa faz |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

As colunas têm a largura do que a caixa tem de fato. Quando uma rota não cabe no console — um prefixo IPv6 longo, por exemplo —, cada rota vira um pequeno bloco, com `via:`, `on:` e `kind:` em linhas próprias, em vez de uma tabela que o terminal quebraria no meio.


:::warning
`show ip route` responde pela tabela do FRR. Numa caixa que está descartando o tráfego, a rota aparece **presente e correta** ali — porque quem encaminha é a FIB do VPP, e a resposta do FRR não diz nada sobre a rota ter chegado lá.

Quando o tráfego não passa e a rota parece certa, use `show route verbose`: ele compara as duas e marca onde discordam.

:::

A coluna VPP diz o que o VPP **tem** — `forward`, `connected`, `local`, `neighbour`, `drop` ou `absent` — e não sim/não. Um prefixo que o VPP descarta de propósito e um que ele nunca ouviu falar são situações diferentes, com causas diferentes.

Endereços locais e rotas por interfaces que o VPP não possui — a de gerência, por exemplo — **não** são marcadas como discordância. Elas estão no FRR e ausentes da FIB corretamente e para sempre.

## Quais daemons rodam

`zebra`, `mgmtd` e `staticd` sobem sempre. `bgpd`, `ospfd`, `ospf6d` e `isisd` são habilitados pelo instalador - o pacote do Debian os traz desligados, e uma caixa instalada sem isso oferecia os protocolos no VTY sem rodar nenhum. O `bfdd`, que roda as sessões BFD, é ligado pelo próprio contêiner de roteamento ao subir, e por isso chega também por uma atualização de correção - mas só a partir do próximo reboot.

`commit check` recusa um `router <protocolo>` cujo daemon não está de pé:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

O autoteste de boot informa quais estão respondendo.

## Drenar a caixa para manutenção: o bit de sobrecarga

É a drenagem do IS-IS. Com ele ligado, a caixa diz a todo mundo para **não transitar por ela**: o que termina nela continua sendo alcançado, mas ela deixa de ser caminho de passagem — que é o que você quer antes de mexer num equipamento em produção.

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

`no set-overload-bit` tira. Aceita também `set-overload-bit on-startup <0-86400>`, que carrega o bit por esse tanto de segundos depois que o protocolo sobe — para a caixa que acabou de reiniciar não atrair tráfego de passagem antes de ter convergido.

O modo de falha desta função não é ligá-la: é **esquecer ligada**. Uma caixa drenada funciona, atende, responde a tudo que você perguntar, e não carrega o tráfego que deveria — por semanas, se ninguém olhar.

Por isso a conferência:

```
show isis adjacency
```

Estando ligado, a tela diz `overload bit set`.


:::info
Essa linha é lida do **LSP que esta caixa está inundando**, não da configuração que pediu o bit. A diferença é o ponto: uma drenagem reportada pelas palavras que a pediram é reportada por uma linha que pode não ter surtido efeito. O que a tela afirma é o que os vizinhos estão recebendo.

Do lado do vizinho, o mesmo fato aparece no `show isis database`, na última coluna `ATT/P/OL` da linha do LSP desta caixa: `OL` é o terceiro dos três, e vale `0/0/1` quando o bit está ligado.

:::

# Três armadilhas de roteamento

## 1. MTU herdada trava o OSPF

O TAP do `linux_cp` vem com a MTU da interface do dataplane: 1500, o padrão da caixa desde a 0.152.1, ou 9000 numa caixa instalada antes dela. Uma interface que herda esse valor sem o outro lado concordar deixa a adjacência OSPF parada em Exchange. Ajuste com `mtu` dentro do bloco `interface` — ele muda a interface do dataplane **e** o TAP dela, juntos.

Vale igual para o OSPFv3: ele também compara MTU antes de fechar a adjacência, e trava do mesmo jeito, sem log nenhum dizendo por quê. O `commit check` avisa quando as duas metades da interface discordam; `ipv6 ospf6 mtu-ignore` é a saída quando os dois lados não podem ser igualados.

## 2. IS-IS não vai sobre IP

IS-IS roda direto sobre o enlace, não sobre IP. Isso muda o que precisa estar certo para a adjacência subir, e um diagnóstico feito por endereço IP não enxerga o problema.

## 3. O CGNAT comendo o próprio plano de controle


:::warning
**Se um pool público contiver um endereço de peering, a sessão BGP cai de forma intermitente sem nada óbvio em lugar nenhum.**

Sessões BGP e adjacências OSPF/IS-IS terminam nos endereços **da própria caixa**. O `bpa-out2in` roda no arco `ip4-unicast`, antes do `ip4-lookup` e portanto antes de o `ip4-local` decidir que o pacote é local — ou seja, ele vê o pacote do BGP primeiro.

:::

Duas defesas, ambas obrigatórias no produto:


1. A criação de pool **é recusada** quando o conjunto público contém um endereço configurado numa interface local. O erro nomeia o endereço e a interface.
2. Um endereço configurado **depois** do pool não tem como ser recusado, então é reportado em nível de erro em `show logging` — operador lê isso, não o stderr do processo do VPP.

Na prática, endereços de pool normalmente **não** são endereços de interface: eles chegam à caixa por uma rota do upstream, não por configuração local.

# Interfaces

As declarações de interface que importam para o roteamento — `mtu`, que muda a interface do dataplane **e** o TAP dela juntos, `urpf strict|loose|off`, e as linhas de OSPF e IS-IS na porta — estão com o resto do bloco em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ). uRPF numa interface interna é o que impede uma origem forjada de ser traduzida.


:::info
**Toda interface com um bloco** `**interface**` **existe para o roteamento com o próprio nome.** Não há linha a escrever: o par que o roteamento enxerga é criado sozinho. `linux-name` só serve para dar **outro** nome. Uma porta que "está configurada e não fala com ninguém" é outro assunto; o self-test do boot diz quais portas ficaram sem par, se alguma ficou.

:::

O resto do que esta página reunia tem página própria:

| Página | O que traz |
|--------|------------|
| [Sistema, SSH, hostname, DNS e contas de usuário](/s/wiki/doc/sistema-ssh-hostname-dns-e-contas-de-usuario-GEgsKRdB1d) | o sistema, o SSH, o nome da caixa, o DNS e as contas de usuário |
| [SNMP e API de gerência no prismash](/s/wiki/doc/snmp-e-api-de-gerencia-no-prismash-rUPSDMbRvb) | o agente SNMP, a API gRPC e os certificados de cliente |
| [Listas de AS-path, de comunidade e route-maps](/s/wiki/doc/listas-de-as-path-de-comunidade-e-route-maps-ZtxK9WLZU8) | as listas de AS-path e de comunidade e as route-maps |

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — o que cada grupo pode mudar
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — OSPF e IS-IS na porta, MTU, uRPF
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, `policy-options` e RPKI
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — o que o agente SNMP responde
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — o que a API oferece a quem integra: papéis, serviços, limites e health check
* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh) — os modos e a árvore de comandos
