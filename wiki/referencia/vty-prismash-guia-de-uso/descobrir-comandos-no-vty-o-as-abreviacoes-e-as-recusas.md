# Descobrir comandos no VTY: o ?, as abreviações e as recusas

Como o VTY ajuda a achar o comando certo, e o que ele recusa na hora. Esta página faz parte de [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).

## Descobrindo comandos

Duas ferramentas, sempre disponíveis:

* **TAB** completa o comando ou lista as opções possíveis no ponto em que você está.
* `**?**` mostra as opções válidas naquele ponto, cada uma com sua descrição.

E onde a árvore espera um **nome**, os dois completam com o que a caixa realmente tem:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Embaixo da dica vem uma nota dizendo quais nomes **criam** uma interface: `<pai>.<tag>` cria uma sub-interface VLAN, `loop<n>` um loopback e `ae<n>` um bundle LACP. Qualquer outro nome que a caixa não tem é recusado no `commit`.

Interfaces vêm do dataplane, com o estado. O `local0` e o TAP de cada par com o Linux ficam de fora da lista: não são interfaces que se configuram. Pools, contas e usuários SNMP vêm da **candidata** — então completam o que você está editando, não só o que já foi commitado.

Uma fonte que não consegue responder simplesmente não oferece nada e deixa a dica no lugar: uma VTY que fica inútil quando o dataplane cai é uma VTY que não serve para consertá-lo.

Ambas são contextuais: dentro de um pool, `?` lista os campos do pool, não os comandos globais.

### Remover o que está configurado: `no` + TAB

Depois do `no`, o TAB completa **o que está configurado ali**, palavra por palavra, e o valor vem inteiro — remover é digitar exatamente o que existe, e é aí que a completação mais ajuda:

* dentro de uma interface, `no ipv4 address <TAB>` insere o endereço que ela tem;
* em `router bgp`, `no neighbor <TAB>` oferece a sessão configurada; `no neighbor X` remove o vizinho e todas as linhas dele, inclusive as das address-families (um peer-group que ainda tem membros é recusado, com os membros nomeados);
* num pool, `no prefix-outside <TAB>` oferece o prefixo dele;
* `no user <TAB>` lista as contas.

O que a caixa recusa remover não é oferecido: uma porta física, a conta `root`, a VRF do backplane, e o `no hostname` nunca leva o nome.

### Palavras opcionais e o fim do comando: `<Enter>`

Depois de um argumento posicional, as palavras opcionais completam uma a uma. Numa rota estática, digitado o next-hop, aparecem `distance`, `tag` e `description` (`d<TAB>` completa); a que já está na linha some da lista; depois da palavra-chave vem a dica do valor dela (`<1-255>`). O mesmo vale para o BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map e para o `logging` do CGNAT.

Quando o comando já está completo, o `?` e o TAB duplo mostram uma linha `<Enter>` — junto das opcionais, se houver:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

A mensagem "(no known options here; the command is passed to FRR)" fica só para o que a VTY de fato não conhece.

### Endereços

O next-hop de uma rota estática completa com os vizinhos que o dataplane resolveu, os vizinhos BGP e os next-hops que outras rotas já usam — só os que estão numa rede de alguma interface — além de `blackhole`, `reject` e `Null0`. O `listen-address` de `ssh`, `snmp` e `api` completa com os endereços da própria caixa. Onde não há o que oferecer, a dica mostra o formato: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D|X:X::X:X>`.

## Abreviações

Você não precisa digitar a palavra inteira. **Qualquer abreviação que sirva a uma única declaração vale pela declaração inteira** — a caixa completa por você antes de ler a linha:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

é exatamente o mesmo que `interface enp1s0`, `no shutdown`, `description uplink da transito` e `mtu 9000`. As palavras que valem são as mesmas que o `?` e o TAB oferecem naquele ponto, então o que a caixa aceita e o que ela oferece nunca discordam.

**O que fica guardado é sempre a grafia inteira.** `show this`, `show configuration` e o arquivo que o `save` grava nunca mostram `no shut`: `mt 9000` aparece como `mtu 9000`, e uma interface ligada com `no shut` simplesmente deixa de ter a linha `shutdown` - a caixa só escreve `shutdown` quando a interface está desligada. A abreviação existe para os seus dedos, não para o arquivo.

### Uma abreviação ambígua é recusada, com os candidatos

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

A caixa não escolhe por você. `ipv address 10.0.0.1/24` também é recusada: são duas famílias de endereço, e adivinhar poria o endereço na errada.

### O que **não** se abrevia

* **Nomes que são seus**, e não da caixa: o nome de uma interface, de um pool, de uma conta. `show interface Te` procura uma interface chamada `Te`; não vira `show interface terse`.
* **As declarações do FRR** dentro de um bloco de roteamento (`router bgp`, `route-map`, `router ospf`). Ali vale a sintaxe do FRR inteira, e esta VTY modela só uma parte dela — abreviar contra um modelo parcial trocaria uma declaração que o roteamento ia executar por outra. Dentro de `interface`, ao contrário, a abreviação vale: `no shut` é `no shutdown`, e `bandwidth`, `link-detect` e as demais palavras do FRR seguem intactas para ele.
* **As declarações dentro de um pool, de uma conta (**`**user**`**) e de um usuário SNMP (**`**snmp-user**`**).** Nesses três blocos a palavra vai inteira.
* **Um arquivo de configuração** editado à mão. O arquivo é lido a cada boot, sem ninguém olhando, e uma abreviação lá é recusada com a lista do que a interface entende. Grave sempre a palavra inteira — é o que o `save` faz.

## Um nome de interface que não existe é recusado

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

`interface enp2s1` — um erro de digitação de `enp2s0` — commitaria limpo, apareceria na configuração em vigor e não faria nada. A recusa sai no `commit` e no `commit check`, e **lista o que a caixa tem**, porque ela já sabe: é a mesma fonte de onde vem a completação, e quem recebe só um "não" tem de ir procurar.

Vale para **qualquer** bloco `interface` com qualquer declaração dentro — endereço, MTU, descrição, lado do CGNAT, VRRP, uma linha do OSPF — e para o `interface <nome> inside|outside` que o nível `cgnat` ainda aceita.

Uma placa que o Linux tem e o dataplane ainda não pegou recebe outra recusa, porque o motivo é outro: `the dataplane does not hold this card`. A placa aparece em `show hardware`, e o dataplane só pega placas quando inicia — `system dataplane restart` é o que a entrega, sem reiniciar a caixa.

As exceções são os nomes que **criam** uma interface: `interface loop<n>`, `interface ae<n>` e `interface <pai>.<tag>`, cujo pai precisa existir. Estão na página de configuração de interface.


:::info
Uma interface do `linux_cp` atende por **mais de um nome** quando o `linux-name` é outro — o do dataplane (`enp1s0`) e o do Linux (`vppwan0`). Os dois são aceitos, porque os dois são reais e o FRR usa o segundo. Uma placa sem `linux-name` chama-se `enp1s0` dos dois lados.

:::


:::warning
No boot é diferente: uma placa que o arquivo salvo cita e o dataplane não tem **não** derruba o arquivo. A caixa aplica tudo o que não depende dela e deixa esperando só o que depende — o bloco da placa, as sub-interfaces, as linhas de roteamento que a citam —, avisa no console e lista o que ficou de fora em `show configuration pending`. Uma linha que a VTY não consegue ler, essa sim, faz o arquivo ser recusado **inteiro**: aplicar metade de um arquivo deixa a caixa segurando metade dele.

Com o dataplane inalcançável a checagem de nomes é **pulada, não reprovada**: uma VTY que não consegue commitar enquanto o dataplane está fora é uma VTY que não serve para consertá-lo.

:::

## Uma linha do FRR é conferida na hora em que é digitada

Dentro de um bloco do roteamento, e no topo para as linhas que vão ao FRR, a linha é entregue ao próprio FRR para conferência **antes** de ir para a candidata. Uma linha que ele não aceita é recusada no prompt, com a resposta dele, e nada é guardado:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

É a gramática inteira do FRR, e funciona mesmo com o daemon do protocolo parado. Um bloco que o FRR recusa não é aberto. Se o FRR não pôde ser consultado, a linha é guardada e o prompt diz que ela não foi conferida; o `commit` confere de novo.

## O que o `?` oferece

Dentro de um bloco, apenas o que vale ali:

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

Seis dessas linhas não são declarações: `top`, `up`, `ping`, `traceroute`, `mtr` e `replace` são **palavras que todo nível do modo de configuração tem**, e aparecem em todos eles. O `rename` aparece só onde há algo a renomear a partir dali — no topo, em `nat`, em `cgnat` e `nat64`, dentro de `router bgp`. No topo do modo de configuração, `top` e `up` ficam de fora da lista — não há nível acima, e a caixa recusa as duas ali.

Numa porta, `member`, `lacp` e `load-balance` não aparecem: são declarações de um bundle `ae<n>`, e é só lá que o `?` as oferece.

Os blocos do roteamento que esta VTY modela — `router bgp` e sua família de endereço, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` e `router static` — oferecem as declarações modeladas, com os argumentos. Um bloco do FRR que ela não modela (`vrf`, `key chain` e outros) oferece `exit` e as palavras de todo nível; ali vale a sintaxe do FRR, conferida por ele na hora em que você digita.

Onde a árvore espera um **nome**, quem responde é a caixa: interfaces vêm do dataplane com o estado, e pools, contas, usuários SNMP, prefix-lists, route-maps, vizinhos e peer groups vêm da **candidata** — completam o que está sendo editado, não só o que já foi commitado.

A completação **ignora maiúsculas e minúsculas** e insere sempre a grafia da máquina: `ENS19` e `Ens19` completam para `enp2s0`.


:::info
Uma fonte que não responde — o dataplane fora, por exemplo — não oferece nada e deixa a dica `<interface>` no lugar. Um VTY que fica inutilizável quando o dataplane cai é um VTY que não serve para consertá-lo.

:::

O prompt nomeia onde você está, inclusive qual pool ou qual interface: `[edit interface enp2s0]`. Sem isso, uma declaração digitada um bloco depois do pretendido cai na interface errada, sem aviso.

# Ver também

* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh) — a página que reúne este assunto
