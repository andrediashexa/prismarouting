# Interface: VRF

Esta página mostra como pôr uma interface numa VRF e como criar a VRF do Linux que o roteamento usa. Use quando um cliente ou a gerência precisa de uma tabela de roteamento própria.


:::info
**Em poucas palavras:** uma **VRF** é uma tabela de roteamento separada, como um roteador dentro do roteador. `vrf <n>` na interface escolhe a tabela. `vrf <nome> table <n>` cria a VRF do Linux com esse nome, para o BGP e as estáticas daquela VRF funcionarem.

:::

# Pôr uma interface numa VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

* A tabela é numérica, igual à de um pool: um número, um significado.
* A tabela 0 é o padrão e não precisa ser escrita.
* Mover uma interface de VRF **leva os endereços junto**: eles são removidos, a interface muda de tabela, e os endereços voltam. Você escreve só a linha do `vrf`; o resto é consequência.

# A VRF do Linux: `vrf <nome> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

**Por que existe.** O roteamento chama uma VRF pelo **nome** (`router bgp 65000 vrf red`, o bloco `vrf red` com as estáticas dele) e acha a tabela dela por um dispositivo VRF do Linux com esse nome.

**O que faz.** `vrf red table 10` cria esse dispositivo na tabela 10, a mesma do `vrf 10` das interfaces. Depois põe nele o lado Linux de cada uma dessas interfaces (o par do linux_cp, ou o `linux-name`). Depois do commit, o BGP da VRF sobe sem nenhum passo no Linux.

| Você faz | No Linux |
|----------|----------|
| `vrf red table 10` | Cria `red` na tabela 10 e o liga |
| `vrf 10` numa interface | O lado Linux dela entra em `red` |
| `no vrf` numa interface | O lado Linux dela sai de `red` |
| `no vrf red table` | Remove `red`; as interfaces saem junto |

Sem `table`, `vrf red` continua sendo o bloco do roteamento, como antes.

## O que é recusado

* nomes que começam por `prisma-` (a `prisma-bp` é da própria caixa);
* o nome `default`;
* as tabelas 253 a 255, do próprio Linux;
* uma tabela que já é de outra VRF;
* a tabela da `prisma-bp` (128).

A `prisma-bp` não aparece no `show running-config` e nunca é tocada.

## Onde a VRF fica salva

As VRFs aparecem no `show running-config` lidas do Linux. O arquivo salvo as cria de novo no boot, antes de o roteamento precisar delas.

# Como saber se deu certo

* `show interface <nome>` mostra a tabela na linha `vrf`.
* `show running-config` mostra a linha `vrf <nome> table <n>`, lida do Linux.

# Próximo passo

* [Interface: a gerência numa VRF própria](/s/wiki/doc/interface-a-gerencia-numa-vrf-propria-280GV0pmfQ) — o caso mais comum de VRF na caixa
* [Multi-tenant com VRF](/s/wiki/doc/multi-tenant-com-vrf-3PDsWxfy6D) — quando cada cliente tem a própria tabela
