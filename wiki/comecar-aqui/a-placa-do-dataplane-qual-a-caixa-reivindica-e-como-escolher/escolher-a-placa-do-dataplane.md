# Escolher a placa do dataplane

Esta página é para quem quer dizer à caixa qual placa o dataplane deve usar, em vez de deixar a escolha automática. O caso típico: guardar placas para o Linux numa caixa com várias.


:::info
**Em poucas palavras:** `system` > `dataplane` > `interface <nome>` faz o dataplane pegar **só** aquela placa. O `commit` guarda a escolha, mas a placa só muda de dono no próximo reinício.

:::

# Nomear a placa

Este comando já foi um passo obrigatório. Hoje é um **override**: uma escolha sua por cima da regra automática. Ele é **exclusivo**: nomear uma placa faz a caixa reivindicar aquela e **nenhuma outra**.

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

* Nomeie a placa que carrega os assinantes. Todas as demais ficam com o Linux.
* `no interface`, no mesmo nível, devolve a escolha para a caixa.

O nome é o que o **Linux** dá à placa. **TAB** e `?` listam as que a caixa tem e marcam qual carrega a rota default:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Só entram na lista as placas que **têm endereço PCI**, as únicas que o dataplane pode receber. `lo`, uma ponte, um *bond* e um *veth* não aparecem. A lista não oferece um nome que a caixa recusaria logo em seguida.

# O que a caixa recusa, e o que só avisa

**A placa que carrega a rota default é aceita**, numa caixa que tem outra placa, se for ela que você nomear. Ela já foi recusada antes. A recusa saiu porque uma caixa nova é configurada no console, e proteger a placa de acesso pela rede não ajudava ninguém nesse momento.

Na hora em que você digita, nada é dito. O que muda é o `commit`: o parágrafo sobre a sua sessão deixa de dizer que ela está a salvo e passa a dizer que ela cai junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**Um nome que a caixa não tem é recusado, e ela diz quais tem:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

Uma recusa acontece no prompt, não depois do `commit`. Nada entra na candidata (a configuração em edição).

# O `commit` guarda; quem move a placa é o reinício

Mudar o override não move placa nenhuma na hora. Entregar a placa ao dataplane tira a placa do Linux e derruba tudo que chega na caixa por ela. Por isso o `commit` para exatamente antes disso e diz onde está o limite:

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

**O parágrafo do meio fala da sua caixa, e muda com ela.** Neste exemplo a gerência está em `enp1s0`, que o Linux continua tendo. Então derrubar o dataplane não derruba a sua sessão. Numa caixa de uma placa só, a mesma tela diz que a sessão cai junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

São quatro respostas possíveis, uma para cada tipo de caixa. A caixa escolhe a sua lendo por onde é alcançada.


:::warning
Quando não consegue ler por onde é alcançada, a caixa **avisa** que a sessão pode cair. Ela prefere errar para esse lado: um aviso desnecessário custa uma janela de manutenção; um "está a salvo" errado deixa a caixa sem ninguém que a alcance.

:::

# Como saber se deu certo

Depois de reiniciar a caixa na janela escolhida, rode `show hardware`. A placa que você nomeou aparece sob `Claimed by the dataplane:`, e as demais continuam com o Linux.

# Ver também

* [Conferir qual placa o dataplane pegou](/s/wiki/doc/conferir-qual-placa-o-dataplane-pegou-z06WXLSLAH)
* [Caixa de uma placa só: a gerência vai junto](/s/wiki/doc/caixa-de-uma-placa-so-a-gerencia-vai-junto-u5qwbfJeO6)
* Volte para [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz)
