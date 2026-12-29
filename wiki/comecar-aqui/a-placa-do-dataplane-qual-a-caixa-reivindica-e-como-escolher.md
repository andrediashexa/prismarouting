# A placa do dataplane: qual a caixa reivindica e como escolher

Para quem tem uma caixa com mais de uma placa, ou precisa guardar uma delas para o Linux: qual placa o dataplane toma, como conferir e como mudar. Uma caixa recém-instalada já encaminha sem você mexer em nada aqui.

## A placa que a caixa escolhe sozinha

**Uma caixa recém-instalada já encaminha.** Você não precisa dizer a ela qual placa usar: o dataplane reivindica as placas sozinho, por uma regra que cabe numa frase e que dá para prever sem consultar nada.


:::info
**O dataplane reivindica todas as placas PCI que esta caixa tem, exceto uma reservada para o Linux, e nunca a última.**

:::

A reserva **não é um ajuste novo**. É a rede de gerência que o instalador já perguntou, lida de volta do arquivo que ele mesmo escreveu. Quem quer de fato uma placa guardada para o Linux diz isso na instalação, e em nenhum outro lugar depois.

O "nunca a última" é a parte que decide o caso mais comum que existe — a máquina virtual de uma placa só. Ali a reserva é ignorada e o dataplane fica com a placa; do contrário a caixa ficaria instalada, correta e sem encaminhar nada, que é justamente o estado que essa regra existe para acabar.

Uma placa cujo endereço, MAC e gateway a caixa **não consiga ler inteiros** não é reivindicada. Um endereço que ela não sabe ler é um endereço que ela não saberia devolver, e entregar a placa nesse estado seria uma entrega sem volta.

### Conferindo o que ela escolheu, e por quê

```
show hardware
```

Além de listar as placas, a tela explica a decisão. Numa caixa de uma placa só, instalada com essa placa como rede de gerência:

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

Numa caixa instalada sem rede de gerência (`none`, o padrão), a frase diz que o dataplane fica com todas e que nenhuma placa está reservada para o Linux, então a caixa é alcançada pelo console.

Numa caixa com várias e uma reservada na instalação, a tela conta as placas (`The dataplane claims 2 of this box's 3 cards`), lista as que o dataplane reivindicou sob `Claimed by the dataplane:` e a reservada sob

```
Reserved for Linux:
```

seguida do nome da placa e da frase que diz que ela é a rede de gerência com que a caixa foi instalada. O nome é sempre o que o Linux deu à placa (`enp4s0`, `enp2s0`): a caixa mantém esse nome para as placas que o dataplane reivindica, e é com ele que elas aparecem em `show interface` e no prompt `[edit interface enp4s0]`. O autoteste de boot diz a mesma coisa no console, para quem está olhando a tela e não digitou nada ainda.

Uma caixa que comesse uma placa em silêncio seria pior do que uma que pergunta; e uma que poupasse uma em silêncio deixaria o operador sem explicação para uma placa ausente. Por isso as duas metades são ditas.

### Quando você quer escolher: `system` > `dataplane`

O comando continua existindo, e mudou de papel: era passo obrigatório, agora é **override**. Ele é **exclusivo** — nomear uma placa faz a caixa reivindicar aquela e **nenhuma outra**:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

É assim que se guarda placa para o Linux numa caixa com várias: nomeie a que carrega os assinantes, e todas as demais ficam. `no interface`, no mesmo nível, devolve a escolha para a caixa.

O nome é o que o **Linux** dá à placa. **TAB** e `?` listam as que a caixa tem e marcam qual carrega a rota default:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Só entram na lista as placas que **têm endereço PCI** — as únicas que o dataplane pode receber. `lo`, uma ponte, um *bond* e um *veth* não aparecem: oferecer um nome que a caixa recusaria em seguida é o contrário do que essa lista serve para fazer.

### Uma recusa na hora em que você digita, e um aviso no commit

**Numa caixa que tem outra placa, a que carrega a rota default é aceita**, se for ela que você nomear. Já foi recusada, e a recusa dizia qual era a outra placa. Ela saiu porque uma caixa nova é configurada no console, e uma recusa que guarda a placa pela qual a caixa é alcançada guarda um passo que ninguém dá pela rede. Na hora em que você digita, nada é dito. O que muda é o `commit`: o parágrafo sobre a sua sessão deixa de dizer que ela está a salvo e passa a dizer o que a caixa de uma placa só diz, que ela cai junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**Um nome que a caixa não tem também é recusado, e ela diz quais tem:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

Nos dois casos nada entra na candidata: a recusa é no prompt, não depois do `commit`.

### O `commit` guarda e recalcula; quem move a placa é o reinício

Mudar o override não move placa nenhuma na hora. A entrega tira a placa do Linux e derruba tudo que chega na caixa por ela, então o `commit` para exatamente antes disso e diz onde está o limite:

```
prisma# [edit] commit
dataplane interface: enp2s0
    stored, and the boot tuning was recomputed for it
    NOT IN EFFECT YET: the dataplane claims its card when it starts, and this
    commit does not restart it
    restarting it hands the card over and ends whatever is reaching this box
    through enp2s0. The path this box is routed out of is 'enp1s0', which Linux
    keeps, so this session is not what it costs
    it is not done for you all the same: nothing here has measured what
    stopping the dataplane costs a box carrying traffic
    reboot the box in a window you have chosen, and it comes up forwarding on
    that card
commit complete
```

**O parágrafo do meio é sobre a sua caixa, e muda com ela.** Nesta a gerência está em `enp1s0`, que o Linux continua tendo, então derrubar o dataplane não derruba a sua sessão. Numa caixa de uma placa só a mesma tela diz que a sessão cai junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

São quatro respostas para quatro caixas, e a caixa escolhe a sua lendo por onde é alcançada. Vale reparar para que lado ela erra quando não consegue ler: ela **avisa**. Uma caixa avisada de uma sessão que nunca ia cair gasta uma janela de manutenção que não precisava; uma caixa a quem se disse que a sessão estava a salvo, e não estava, é uma caixa que ninguém alcança.

## A caixa de uma placa só

Numa máquina virtual com uma placa virtual — que é como a maioria das pessoas conhece este produto — não existe segunda placa. A regra já resolve: **a placa vai para o dataplane e o endereço de gerência vai junto com ela**, sem você digitar nada.

Como isso funciona: o dataplane fica com a porta e mantém, do lado do Linux, uma interface emparelhada com ela. O endereço de gerência passa a morar nessa interface. A caixa deixa de ser alcançada *ao lado* do dataplane e passa a ser alcançada *através* dele. A placa mantém o mesmo MAC na travessia, então nada do outro lado do cabo precisa reaprender nada.

O caminho de volta — endereço, MAC e gateway — é **calculado no boot**, lido da placa na janela em que ela ainda é legível, e não sobrevive ao boot que o calculou. Um registro escrito num `commit` descreveria a caixa do dia em que foi escrito; este não tem como estar velho. A rota default é reposta no Linux junto do endereço, que é o que mantém a caixa alcançável fora da própria sub-rede.


:::warning
Se a caixa subir com a placa entregue e **nada** do outro lado tiver ficado com ela, ela avisa no console em vez de subir calada:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

:::

# Como conferir

* `show hardware` lista as placas que o dataplane reivindicou, e a de gerência não está entre elas.
* Numa caixa de uma placa só, a caixa continua alcançável depois do reinício que entrega a placa ao dataplane.

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — o caminho da ISO ao primeiro CGNAT
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — quantas placas a máquina precisa
* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) — quando a gerência não pode ficar na rede principal

### Placa sem driver no DPDK

O dataplane usa as placas pelo DPDK, e nem toda placa tem driver nele. As portas onboard de muitos servidores não têm: as do HP DL360 Gen9 (Broadcom BCM5719), por exemplo. Intel X520, X710 e i350 têm.

Uma placa assim **funciona mesmo assim**, pelo driver do Linux, e o Prisma avisa no login, no `show interface` e no `show hardware`:

* `NOT LOADED BY DPDK`: a porta encaminha, mas sem a capacidade de comutação do DPDK. O processador copia cada pacote. Serve para teste, gerência e pouco tráfego; para assinantes, use uma placa com driver no DPDK.
* `NOT IN THE DATAPLANE (VPP)`: a porta não comuta nem roteia nada. Só o Linux a tem.

A placa por onde a caixa é acessada continua no Linux.

Há dois outros casos:

* **O DPDK tem driver, mas não consegue iniciar a placa.** O aviso diz `which could not start it`. A caixa devolve a placa ao driver do Linux e segue funcionando. Pode ser o firmware da placa ou, em servidores HP ProLiant, uma reserva de memória do próprio servidor. `system dataplane restart` tenta de novo pelo DPDK.
* **Nem o Linux tem driver.** A placa não vira interface, e o aviso a mostra pelo endereço PCI.
