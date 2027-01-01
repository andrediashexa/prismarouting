# Interface: sub-interfaces, VRF, túneis, bundles e loopbacks

Esta página reúne as interfaces que não são só uma porta física: sub-interfaces com VLAN, interfaces em VRF, túneis, bundles LACP e loopbacks. Ela faz parte de [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).


:::info
**Em poucas palavras:** loopbacks, bundles, túneis e sub-interfaces **nascem quando você os nomeia** (`interface loop0`, `interface ae0`, `interface tun0`, `interface enp3s0.100`) e somem com `no interface <nome>`. A VRF é uma linha (`vrf <n>`) dentro de qualquer interface.

:::

# Um exemplo que junta os assuntos

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* `interface loop0` cria o loopback só por ser nomeado.
* `ipv4 address 10.99.0.1/32` dá a ele um endereço que nunca cai junto com uma porta.
* `commit` aplica. O loopback entra no Linux e no roteamento como `loop0`, sem linha a mais.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [Interface: loopbacks, bundles LACP e túneis](/s/wiki/doc/interface-loopbacks-bundles-lacp-e-tuneis-FlFyL2G1qh) | Como criar uma interface que está sempre no ar, juntar portas num bundle e criar um túnel |
| [Interface: sub-interfaces e VLAN](/s/wiki/doc/interface-sub-interfaces-e-vlan-gzhIgPP00g) | Como criar uma sub-interface com tag, do começo ao fim, e o que é recusado |
| [Interface: VRF](/s/wiki/doc/interface-vrf-esAlSj8Pt9) | Como pôr uma interface numa tabela de roteamento separada e criar a VRF do Linux |
| [Interface: a gerência numa VRF própria](/s/wiki/doc/interface-a-gerencia-numa-vrf-propria-280GV0pmfQ) | Como isolar a gerência numa VRF e por onde sai cada serviço da caixa |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a página que reúne este assunto
