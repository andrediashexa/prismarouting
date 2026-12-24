# Interface: sub-interfaces, VRF, túneis, bundles e loopbacks

Interfaces que não são só uma porta: sub-interfaces e VLAN, VRF, túneis, bundles LACP e loopbacks. Esta página faz parte de [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

## Loopbacks

Um endereço numa porta física some junto com a porta. Um `router-id` de BGP, de OSPF ou de IS-IS, um `update-source` de iBGP que sobrevive à queda de um enlace, um endereço de origem de SNMP ou de log que não muda de lugar — todos querem uma interface que está sempre no ar.

**Nomear um loopback é o que o cria**, do mesmo jeito que nomear uma sub-interface: não há mais nada no equipamento de onde criá-lo.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

O loopback entra no Linux e no roteamento com o próprio nome, `loop0`, sem linha nenhuma a mais — como qualquer outra interface.

`loop<n>` é a grafia do próprio dataplane, e o número que você escrever é o número que ele recebe: `loop3` produz `loop3`, e não o próximo livre. Assim a configuração e o `show interface` não podem discordar sobre como a coisa se chama.

`no interface loop0` desfaz o caminho inteiro — endereço, par e interface. Uma **porta física** continua sendo recusada: não é algo que uma configuração possa remover, e aceitar as palavras prometeria o que o `commit` não entrega.

## Bundles LACP (802.3ad)

Duas ou mais portas viram uma interface só, `ae<n>`, como no Junos. O bundle é criado quando é nomeado, igual a um loopback, e cada porta entra com `member`:

```
configure
 interface ae0
  member enp4s0
  member enp5s0
  lacp rate fast
  ipv4 address 10.9.0.1/24
  exit
 commit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `member <porta>` | uma porta no bundle; pode repetir |        |
| `lacp mode active\|passive` | quem começa a negociação | `active` |
| `lacp rate fast\|slow` | LACP a cada segundo ou a cada 30 | `slow` |
| `load-balance l2\|l23\|l34` | como os fluxos se espalham pelos membros | `l34`  |
| `no member <porta>` | tira a porta do bundle |        |
| `no interface ae0` | desfaz o bundle; as portas voltam a ser portas |        |

Endereços, MTU, descrição, OSPF, BGP e o lado do CGNAT vão no `ae0`, nunca nos membros. O `commit` recusa um membro que a caixa não tem, uma porta em dois bundles e um membro com configuração própria.

Mudar `lacp mode`, `lacp rate` ou `load-balance` refaz o bundle: o balanceamento é fixado na criação, e o modo e o ritmo na entrada de cada membro. Por isso a mudança derruba o bundle por um instante, e é melhor fazê-la numa janela.

`show lacp` mostra o estado de cada membro. Um membro que está no bundle aparece com `MUX-state: COLLECTING_DISTRIBUTING`.

Medido num laboratório contra um bond 802.3ad do Linux: os dois membros negociaram e ficaram agregados dos dois lados, o tráfego atravessou o bundle e continuou atravessando com um membro cortado.

## Túneis GRE e IPIP

`interface tun<n>` (de `tun0` a `tun1023`) cria um túnel, igual a um loopback ou um bundle: o túnel nasce quando é nomeado e sai com `no interface tun<n>`. O que ele é — GRE ou IPIP, as duas pontas e a tabela por onde viajam os pacotes de fora — vem das linhas `tunnel`; o resto (endereços, `vrf`, `mtu`, `tcp-mss`, OSPF) é igual ao de qualquer interface. **GRE e IPIP não cifram nada**, e a caixa diz isso em toda tela que mostra um túnel. A página [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) tem a referência completa. Com `tunnel source <interface>` a origem do túnel é o endereço que aquela interface tiver, e o túnel acompanha uma concessão DHCP que troca de endereço.

## Sub-interfaces e VLAN

**Como se cria uma, do começo ao fim.** Basta digitar um nome que a caixa ainda não tem, no formato `<pai>.<tag>`: é isso que cria a sub-interface. O `?` diz isso na linha abaixo da lista de interfaces — ele oferece as que existem, e a nota embaixo diz quais nomes criam uma nova.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```

Depois disso a sub-interface existe no dataplane, carrega a tag, e ganha o próprio par no Linux com o mesmo nome, como toda interface que tem um bloco — então o Linux e o roteamento a enxergam com o endereço:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      tap4096 enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

**Se o pai estiver** `**shutdown**`**, a sub-interface fica esperando — e o** `**commit**` **passa assim mesmo.** O VPP não sobe uma sub-interface enquanto a interface-pai está down, então a caixa não tenta e diz isso:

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

Uma sub-interface é uma interface: tudo da tabela acima vale dentro dela.

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`no interface enp3s0.100` remove a sub-interface **e o que estava nela** — um endereço deixado para trás descreveria uma porta que não existe.


:::warning
**O número depois do ponto tem de ser igual à tag externa.** `enp3s0.7` com `vlan 100` é recusado.

O equipamento nomeia a sub-interface pela tag, e a configuração em vigor é lida do equipamento. Se os dois nomes pudessem divergir, você leria um nome e a caixa teria outro.

:::


:::warning
**A tag vai de 1 a 4094, nas duas posições.** `vlan 0`, `vlan 4095` e qualquer número acima disso são recusados na hora em que você digita - e o mesmo vale para a tag interna, `vlan 100 inner 0` e `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

Zero e 4095 são reservados pelo próprio 802.1Q: zero é a marcação de prioridade, um quadro que carrega o cabeçalho de tag e nenhuma VLAN dentro, e 4095 não é atribuível. Nenhum switch do outro lado entrega uma nem outra, então uma sub-interface construída em cima delas fica com cara de configurada e não carrega nada.

:::

Numa sub-interface de duas tags (`inner`), quadros que chegam com **mais** de duas tags e o mesmo par externo/interno também casam. Se o seu desenho depende de casar exatamente duas, confirme o comportamento antes de colocar em produção.

## VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

A tabela é numérica, igual à de um pool — um número, um significado. A tabela 0 é o padrão e não precisa ser escrita.

Mover uma interface de VRF **leva os endereços junto**: eles são removidos, a interface muda de tabela, e os endereços voltam. Você escreve só a linha do `vrf`; o resto é consequência.

### A VRF do Linux: `vrf <nome> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

O roteamento chama uma VRF pelo **nome** — `router bgp 65000 vrf red`, o bloco `vrf red` com as estáticas dele — e acha a tabela dela por um dispositivo VRF do Linux com esse nome. `vrf red table 10` cria esse dispositivo na tabela 10, a mesma do `vrf 10` das interfaces, e coloca nele o lado Linux de cada uma dessas interfaces (o par do linux_cp, ou o `linux-name`). Depois do commit o BGP da VRF sobe sem nenhum passo no Linux.

| Você faz | No Linux |
|----------|----------|
| `vrf red table 10` | cria `red` na tabela 10 e o liga |
| `vrf 10` numa interface | o lado Linux dela entra em `red` |
| `no vrf` numa interface | o lado Linux dela sai de `red` |
| `no vrf red table` | remove `red`; as interfaces saem junto |

Sem `table`, `vrf red` continua sendo o bloco do roteamento, como antes.

São recusados: nomes que começam por `prisma-` (a `prisma-bp` é da própria caixa), o nome `default`, as tabelas 253 a 255 do próprio Linux, uma tabela que já é de outra VRF e a tabela da `prisma-bp` (128). A `prisma-bp` não aparece no `show running-config` e nunca é tocada.

As VRFs aparecem no `show running-config` lidas do Linux, e o arquivo salvo as cria de novo no boot, antes de o roteamento precisar delas.

### A gerência numa VRF própria

O passo a passo está em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R).

Para a tabela principal levar a default dos assinantes e a gerência continuar acessível pelo gateway dela, a placa de gerência vai para uma VRF como qualquer interface, com as rotas dela (as duas defaults, IPv4 e IPv6, e qualquer outra rede de gerência) no bloco `vrf` do roteamento, e `system` > `management` > `vrf` diz à caixa que os serviços dela moram ali:

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

O `router static` é só a tabela principal. Rota estática de uma VRF vai no bloco `vrf <nome>` dela, fechado com `exit` ou `exit-vrf`.

Faça com `commit confirmed 10` e confirme com `commit` depois de entrar de novo pelo endereço de gerência, por IPv4 e por IPv6. Se a sessão cair, ninguém confirma e o rollback desfaz tudo: a VRF, as regras e os ajustes do kernel. A caixa volta a responder pela tabela principal.

Até a 0.152.5, logo depois de a placa entrar na VRF o endereço IPv6 dela podia ficar sem resposta por mais de 20 segundos, às vezes até a caixa falar primeiro com o gateway: o dataplane descartava as solicitações de vizinho que chegavam por multicast para uma interface movida de tabela. A partir da 0.152.6 ele responde já à primeira, nessa VRF e em qualquer outra.

Até a 0.152.6, numa caixa ocupada, tirar a VRF (um `commit confirmed` que expirou, por exemplo) e pô-la de volta podia deixar a default IPv6 da VRF fora do Linux até o FRR reiniciar: o zebra ficava com a rota conectada da placa inativa. A partir da 0.152.7 a caixa troca a placa de VRF sem endereço nenhum nela, espera o zebra acompanhar antes de devolver os endereços e só remove uma VRF depois de o zebra soltá-la. Vale para a gerência e para a VRF de qualquer cliente. Se o zebra demorar mais de 10 segundos, o commit segue e avisa, e o `show log` guarda o que ele ainda tinha.

**Placa de gerência que o dataplane não tem** (a partir da 0.155.19). Numa máquina virtual a placa de gerência costuma ser uma virtio que o Linux guarda ao lado das placas que o dataplane pega, como a `enp1s0` com o endereço que o instalador pôs em `/etc/network/interfaces.d/prisma-routing`. Ela entra na VRF do mesmo jeito, com `interface enp1s0` e `vrf 100`: a caixa move só o lado Linux, leva junto os endereços e a rota default do instalador, e põe essa default na tabela da VRF como o caminho de volta. Um `commit confirmed` que expira a tira de novo, com a default de volta na tabela principal, e o SSH volta a responder por ela. Até a 0.155.18 esse commit passava no `commit check` e falhava ao aplicar (`the dataplane does not have it`), e com a gerência na tabela principal a default do instalador ganhava da do `router static`: o dataplane ficava sem default para os assinantes. Numa placa dessas o bloco aceita só `vrf`; endereços, MTU, descrição e protocolos de roteamento ficam no Linux, e o `commit check` os recusa, como recusa um nome que nem o dataplane nem o Linux têm e uma `vrf` cuja tabela nenhum `vrf <nome> table <n>` cria. Pelo mesmo caminho, uma interface do Linux posta numa VRF à mão passa a fazer parte da configuração: um `rollback` para uma revisão sem ela a tira da VRF.

| O quê | Por onde vai |
|-------|--------------|
| SSH, API, SNMP e o prisma-web entrando, IPv4 e IPv6 | pela VRF de gerência; a resposta segue a conexão |
| DNS, NTP, download do `system upgrade`, traps, `system logging`, export do container de log | pelas rotas da gerência, a menos que a tabela principal tenha uma rota específica para o destino |
| IPFIX por UDP gerado pelo dataplane | pela tabela principal: o VPP manda por conta própria. Coletor atrás da gerência precisa de rota específica na principal, ou do export por TCP |

Sem `system` > `management` > `vrf mgmt` a placa fica na VRF e a caixa **não** responde por ela: os serviços escutam na tabela principal, e o snmpd e o sshd que escutam no endereço de gerência nem sobem. Com ele, a caixa liga `tcp_l3mdev_accept`/`udp_l3mdev_accept`, `ip_nonlocal_bind` (IPv4 e IPv6) e `keep_addr_on_down` do IPv6, e põe duas regras por família para o tráfego dela mesma - no commit e em todo boot, antes de o snmpd, o sshd e a API subirem. `show system management` mostra o que está configurado e o que está valendo no host. `no vrf` dentro de `management` volta tudo para a tabela principal. `commit check` recusa uma VRF que a configuração não cria, ou sem nenhuma interface dentro.

Para o SSH responder só na gerência, IPv4 e IPv6, liste os dois endereços dela em `ssh listen-address` (desde a 0.152.5), como no `snmp` e no `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. Com a gerência na VRF, o `commit` aceita esses endereços mesmo estando na VRF, porque o `ip_nonlocal_bind` deixa o sshd escutar neles; sem o `vrf` em `management`, recusa.

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a página que reúne este assunto
