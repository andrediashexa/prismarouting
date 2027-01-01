# PPPoE 1: portas e pool do CGNAT

Primeiro passo do roteiro PPPoE: deixar a porta de acesso pronta para os assinantes e criar a saída e o pool do CGNAT que vai traduzir as sessões.

# 1. Prepare a porta de acesso e a VLAN

A porta de acesso não precisa de endereço IP. Os assinantes falam PPPoE com ela, não IP. Ela só precisa estar ligada e, se os assinantes chegam marcados com VLAN, ter a sub-interface com a tag:

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description acesso-olt
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp1s0.100
prisma# [edit interface enp1s0.100] vlan 100
prisma# [edit interface enp1s0.100] exit
```

| Linha | Para quê |
|-------|----------|
| `no shutdown` em `enp1s0` | Liga a placa. A sub-interface sobe junto com ela |
| `interface enp1s0.100` | Digitar um nome novo no formato `<pai>.<tag>` cria a sub-interface |
| `vlan 100` | A tag que os CPEs mandam. Uma só por sub-interface |

Se os assinantes chegam sem tag, use a própria `enp1s0` como interface de acesso no bloco `pppoe` e pule a sub-interface. As duas formas podem conviver na mesma placa. A sub-interface, campo a campo, está em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

# 2. Configure a saída e o pool do CGNAT

Cada sessão PPPoE vira uma interface no dataplane (a parte que encaminha os pacotes). A caixa liga essa interface ao CGNAT sozinha, assim que a sessão recebe endereço. O endereço da sessão é traduzido pelo pool cujo `prefix-inside` o contém, exatamente como um assinante atrás de uma porta `cgnat inside`.

Por isso a porta de acesso **não** leva `cgnat inside`. Você precisa da porta de saída e de um pool que cubra os endereços que as sessões vão receber:

```
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool assinantes-pppoe
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool assinantes-pppoe] block-size 512
prisma# [edit nat / cgnat / pool assinantes-pppoe] ports 1024 65535
prisma# [edit nat / cgnat / pool assinantes-pppoe] mode deterministic
prisma# [edit nat / cgnat / pool assinantes-pppoe] top
```

O pool é um pool de CGNAT como qualquer outro. A escolha entre determinístico e dinâmico, o tamanho do bloco, o anúncio do prefixo público em BGP e o coletor IPFIX são os de [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7), e valem igual aqui.


:::info
**Todo** `**address-pool**` **precisa caber dentro de um** `**prefix-inside**`**.**

* Uma sessão cujo endereço nenhum pool do CGNAT cobre conecta e recebe endereço, mas tudo o que ela envia é descartado (a caixa conta como `no pool for source address`).
* Por isso o `commit` (e o `commit check`) recusa um `address-pool` com qualquer parte fora de todo `prefix-inside`, e diz qual faixa ficou de fora. Tirar ou encolher o pool que a cobria é recusado do mesmo jeito.
* Só contam pools sem `vrf`, ou com `vrf 0`: as sessões ficam na tabela principal.
* Assinantes com endereço **público** que devem sair sem tradução são permitidos por um `prefix-list-inside` cujo `deny` cobre esses endereços.
* Os `Framed-IP-Address` do seu RADIUS o `commit` não enxerga. Mantenha-os você dentro de um `prefix-inside` (ou de um `deny`).

:::

# Próximo passo

[PPPoE 2: os servidores RADIUS](/s/wiki/doc/pppoe-2-os-servidores-radius-VtvxmTOArA)
