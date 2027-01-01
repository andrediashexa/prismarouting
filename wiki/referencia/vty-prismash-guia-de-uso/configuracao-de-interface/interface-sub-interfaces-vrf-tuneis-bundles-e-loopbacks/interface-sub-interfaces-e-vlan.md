# Interface: sub-interfaces e VLAN

Esta página mostra como criar uma sub-interface com VLAN, do começo ao fim, e o que a caixa recusa. Use para terminar assinantes ou clientes em VLANs numa mesma porta física.


:::info
**Em poucas palavras:** digite `interface <pai>.<tag>` com um nome que a caixa ainda não tem, ponha `vlan <tag>` e o endereço, e dê `commit`. O número depois do ponto tem de ser igual à tag externa.

:::

Uma **sub-interface** é uma fatia lógica de uma porta física: ela recebe só os quadros marcados com uma tag de **VLAN** (802.1Q).

# Criar uma, do começo ao fim

Basta digitar um nome que a caixa ainda não tem, no formato `<pai>.<tag>`: é isso que cria a sub-interface. O `?` diz isso na linha abaixo da lista de interfaces: ele oferece as que existem, e a nota embaixo diz quais nomes criam uma nova.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```


1. `interface enp3s0.100` cria a sub-interface na porta `enp3s0`.
2. `vlan 100` dá a ela a tag 100, igual ao número do nome.
3. `ipv4 address` põe o endereço.
4. `commit` aplica.

Depois disso, a sub-interface existe no dataplane e carrega a tag. Ela ganha o próprio par no Linux, com o mesmo nome, como toda interface que tem um bloco. Então o Linux e o roteamento a enxergam com o endereço:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

Uma sub-interface é uma interface: tudo o que vale numa interface vale dentro dela (ver [Interface: todos os comandos](/s/wiki/doc/interface-todos-os-comandos-8MfggM0DA7)).

# Duas tags (`inner`)

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`vlan 200 inner 10` cria uma sub-interface de duas tags: a externa 200 e a interna 10.

Numa sub-interface de duas tags, quadros que chegam com **mais** de duas tags e o mesmo par externo/interno também casam. Se o seu desenho depende de casar exatamente duas, confirme o comportamento antes de colocar em produção.

# O que é recusado e o que só gera aviso

**Se o pai estiver** `shutdown`**, a sub-interface fica esperando, e o** `commit` **passa assim mesmo.** O VPP (o motor do dataplane) não sobe uma sub-interface enquanto a interface-pai está down, então a caixa não tenta e diz isso:

```
warning: interface enp4s0.100: left shut down
    the dataplane will not bring a sub-interface up while its parent is down,
    and enp4s0 is shut down; 'no shutdown' on enp4s0 brings both up
```

Um `no shutdown` no pai sobe os dois. É um aviso e não uma recusa: o `commit` aplica o resto normalmente.

**O pai precisa existir.** `interface ens99.100` numa caixa sem `ens99` é recusado no `commit`, nomeando o pai:

```
error: interface ens99.100: its parent ens99 is not on this box
error: candidate did not pass validation; nothing applied
```


:::warning
**O número depois do ponto tem de ser igual à tag externa.** `enp3s0.7` com `vlan 100` é recusado.

O equipamento nomeia a sub-interface pela tag, e a configuração em vigor é lida do equipamento. Se os dois nomes pudessem divergir, você leria um nome e a caixa teria outro.

:::


:::warning
**A tag vai de 1 a 4094, nas duas posições.** `vlan 0`, `vlan 4095` e qualquer número acima disso são recusados na hora em que você digita. O mesmo vale para a tag interna: `vlan 100 inner 0` e `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

Zero e 4095 são reservados pelo próprio 802.1Q. Zero é a marcação de prioridade: um quadro que carrega o cabeçalho de tag e nenhuma VLAN dentro. 4095 não é atribuível. Nenhum switch do outro lado entrega uma nem outra, então uma sub-interface construída em cima delas fica com cara de configurada e não carrega nada.

:::

# Remover

`no interface enp3s0.100` remove a sub-interface **e o que estava nela**: um endereço deixado para trás descreveria uma porta que não existe. Não existe `no vlan`: veja [Interface: shutdown e no](/s/wiki/doc/interface-shutdown-e-no-lbertlxtpI).

# Como saber se deu certo

`show interface` mostra a sub-interface com `State` `up`, o endereço e o par na coluna `Linux`, como no exemplo acima. Se ela ficou down, confira se o pai está em `shutdown`.

# Ver também

* [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) — a visão geral destes assuntos
