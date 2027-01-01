# O ? e o TAB: completar comandos, nomes e endereços

Esta página mostra como usar o `?` e o TAB para descobrir o que digitar, sem decorar comandos. Vale em qualquer nível da VTY.


:::info
**Em poucas palavras:** TAB completa; `?` lista as opções com uma descrição. Onde a VTY espera um nome, os dois oferecem o que a caixa realmente tem. Depois de `no`, oferecem o que está configurado ali.

:::

# As duas ferramentas

| Tecla | O que faz |
|-------|-----------|
| **TAB** | completa o comando, ou lista as opções possíveis no ponto em que você está |
| `?`   | mostra as opções válidas naquele ponto, cada uma com sua descrição |

As duas são **contextuais**: dentro de um pool, `?` lista os campos do pool, não os comandos globais.

# Nomes: a caixa oferece o que tem

Onde a VTY espera um **nome**, o `?` e o TAB completam com o que existe:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Embaixo da dica vem uma nota dizendo quais nomes **criam** uma interface:

| Nome | O que cria |
|------|------------|
| `<pai>.<tag>` | uma sub-interface VLAN |
| `loop<n>` | um loopback |
| `ae<n>` | um bundle LACP (várias portas agindo como uma) |

Qualquer outro nome que a caixa não tem é recusado no `commit`.

De onde vem cada lista:

| O que completa | De onde vem |
|----------------|-------------|
| interfaces     | do **dataplane** (a parte que encaminha os pacotes), com o estado de cada uma. O `local0` e o TAP de cada par com o Linux ficam de fora: não são interfaces que se configuram |
| pools, contas, usuários SNMP, prefix-lists, route-maps, vizinhos e peer groups | da **candidata**: completam o que você está editando, não só o que já foi commitado |

A completação **ignora maiúsculas e minúsculas** e insere sempre a grafia da máquina: `ENS19` e `Ens19` completam para `enp2s0`.


:::info
Uma fonte que não responde (o dataplane fora, por exemplo) simplesmente não oferece nada e deixa a dica `<interface>` no lugar. Uma VTY que fica inútil quando o dataplane cai não serve para consertá-lo.

:::

# Remover o que está configurado: `no` + TAB

Depois do `no`, o TAB completa **o que está configurado ali**, palavra por palavra, e o valor vem inteiro. Remover é digitar exatamente o que existe, e é aí que a completação mais ajuda.

| Onde | O que digitar | O que o TAB oferece |
|------|---------------|---------------------|
| dentro de uma interface | `no ipv4 address <TAB>` | o endereço que ela tem |
| em `router bgp` | `no neighbor <TAB>` | a sessão configurada |
| num pool | `no prefix-outside <TAB>` | o prefixo dele      |
| no topo | `no user <TAB>` | as contas           |

Em `router bgp`, `no neighbor X` remove o vizinho e todas as linhas dele, inclusive as das address-families. Um peer-group que ainda tem membros é recusado, com os membros nomeados.

O que a caixa recusa remover não é oferecido: uma porta física, a conta `root`, a VRF do backplane. E o `no hostname` nunca leva o nome.

# Palavras opcionais e o fim do comando: `<Enter>`

Depois de um argumento posicional, as palavras opcionais completam uma a uma. Exemplo numa rota estática, já com o next-hop digitado:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

* `d<TAB>` completa a opcional que começa com `d`.
* A opcional que já está na linha some da lista.
* Depois da palavra-chave vem a dica do valor dela (`<1-255>`).
* A linha `<Enter>` aparece no `?` e no TAB duplo quando o comando já está completo, junto das opcionais, se houver.

O mesmo vale para o BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map e para o `logging` do CGNAT.

A mensagem "(no known options here; the command is passed to FRR)" fica só para o que a VTY de fato não conhece.

# Endereços

| Onde | O que completa |
|------|----------------|
| next-hop de uma rota estática | os vizinhos que o dataplane resolveu, os vizinhos BGP e os next-hops que outras rotas já usam (só os que estão numa rede de alguma interface), além de `blackhole`, `reject` e `Null0` |
| `listen-address` de `ssh`, `snmp` e `api` | os endereços da própria caixa |
| onde não há o que oferecer | a dica do formato: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D\|X:X::X:X>` |

# Próximo passo

[O que o ? lista em cada nível](/s/wiki/doc/o-que-o-lista-em-cada-nivel-KtPWtXLCSE)
