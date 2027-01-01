# Rotas estáticas: o bloco router static

Esta página mostra como criar rotas estáticas: as rotas que você escreve à mão, sem protocolo nenhum. É a primeira coisa que se configura numa caixa nova.


:::info
**Em poucas palavras:** dentro de `router static`, cada rota é `<prefixo> next-hop <próximo-salto>`. Uma rota é o par prefixo + próximo salto: digitar o mesmo par de novo muda a rota. Rotas de uma VRF ficam no bloco `vrf <nome>`.

:::

# Exemplo completo

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```


1. A rota padrão IPv4 sai por `200.150.0.1`.
2. `192.168.0.0/24` sai por `172.16.0.1`, com distância 200, marca 100 e uma descrição.
3. `2001:db8::/32` é IPv6 — a família sai do próprio prefixo.

# Os comandos

| Comando | O que faz |
|---------|-----------|
| `<prefixo> next-hop <próximo-salto\|interface\|blackhole\|Null0\|reject>` | uma rota estática |
| `... distance <1-255>` | a distância administrativa (a preferência entre rotas de origens diferentes); sem ela vale a do roteamento |
| `... tag <1-4294967295>` | uma marca numérica, que uma política de redistribuição pode casar |
| `... bfd [multi-hop] [source <endereço>] [profile <nome>]` | a rota sai da tabela enquanto a sessão BFD até o próximo salto estiver caída ([BFD](/s/wiki/doc/bfd-a-queda-do-vizinho-em-milissegundos-hdtiyIxNR1)) |
| `... description <texto>` | um texto seu sobre a rota, até 63 caracteres; vai sempre por último |
| `no <prefixo> next-hop <próximo-salto>` | remove a rota, com o que ela tiver de distância, tag e descrição |
| `exit`  | sai do bloco |

* `distance` e `tag` podem vir em qualquer ordem.
* **Uma rota é o prefixo e o próximo salto.** Digitar o mesmo par de novo muda aquela rota, não cria uma segunda ao lado. Para mudar só a descrição, digite a rota inteira de novo com a descrição nova.
* **A família sai do prefixo.** Prefixo com dois-pontos é IPv6 e não pode ser outra coisa, então não existe um comando para cada família. Pedir a família outra vez seria dar ao operador a chance de se contradizer.
* **A descrição fica guardada na própria caixa**, porque o roteamento não tem onde guardá-la. Ela aparece em `show configuration` e `show running-config` junto da rota, entra no `commit` e no `rollback` como qualquer outra mudança, e some sozinha se a rota deixar de existir.


:::warning
**A forma** `**route <prefixo> <próximo-salto>**` **dentro do bloco não existe mais.** Ela é recusada no prompt e também num arquivo salvo. Uma caixa cujo arquivo salvo ainda tem essa forma recusa o arquivo inteiro no boot e sobe sem configuração nenhuma. Numa caixa que tem rota estática, rode `save` depois de atualizar e antes de reiniciar: ele grava as rotas em vigor já na forma nova. [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) explica.

:::

# Próximo salto fora de qualquer rede: recusado

`commit check` recusa um próximo salto que não está em nenhuma rede conectada:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

Aceita, essa rota ficaria no FRR e nunca chegaria à tabela de encaminhamento.

A recusa nomeia a rota **no bloco em que ela está** — `router static / 10.55.0.0/16 next-hop ...` — e não como uma linha solta. É assim mesmo quando a rota foi digitada no topo, na grafia do roteamento, `ip route ...`: a caixa mostra onde a rota mora na configuração, que é onde você vai editá-la. Uma estática dentro de uma VRF não tem grafia de topo nenhuma para procurar, e é por isso que o bloco aparece.

# Rotas de uma VRF

`**router static**` **é a tabela principal.** As rotas estáticas de uma VRF (uma tabela de roteamento separada) ficam no bloco `vrf <nome>` do roteamento, na grafia dele — `ip route <prefixo> <próximo-salto>` ou `ipv6 route ...` —, e o bloco fecha com `exit` ou `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

* O `commit check` confere o próximo salto na tabela **daquela VRF**, não na principal: um próximo salto que só existe na principal é recusado ali, e um que só existe na VRF é aceito.
* Uma VRF que o roteamento ainda não tem ativa — sem o `vrf <nome> table <n>` que cria o dispositivo dela no Linux — não tem tabela contra a qual conferir. A caixa diz que aquelas rotas não foram conferidas, e não recusa.

# Como saber se deu certo

`show route` deve listar a rota com o próximo salto e a interface, e `forward` na coluna `Kind` (veja [Ver a tabela de rotas e os daemons](/s/wiki/doc/ver-a-tabela-de-rotas-e-os-daemons-sHCGHdFNG0)).

# Próximo passo

* [OSPF e OSPFv3: os blocos router ospf e router ospf6](/s/wiki/doc/ospf-e-ospfv3-os-blocos-router-ospf-e-router-ospf6-NUWUHnuG1N)
