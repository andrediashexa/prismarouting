# Gerência numa VRF própria

A placa de gerência e as rotas dela numa VRF, para que a rota default dos assinantes fique sozinha na tabela principal e a caixa continue respondendo SSH, API e SNMP pelo gateway da gerência.

## O que você vai montar

```mermaid
flowchart LR
    NOC["NOC<br/>198.51.100.0/24"] --> GW["gateway da gerência<br/>192.0.2.1"]
    GW --> M["enp1s0 · gerência<br/>VRF mgmt, tabela 100<br/>192.0.2.10/24"]
    M --> BOX["Prisma Routing"]
    BOX --> UP["enp3s0 · uplink<br/>tabela principal<br/>203.0.113.2/24"]
    UP --> ISP["upstream<br/>203.0.113.254"]
```

Sem a VRF, a rota default do instalador (o caminho pelo qual você chega à caixa) e a default dos assinantes disputam a mesma tabela, e a do instalador ganha: o tráfego dos assinantes sai pela gerência, ou é descartado. Com a VRF, cada uma tem a sua tabela.

## A configuração completa

```
vrf mgmt table 100
interface enp1s0
 description gerencia
 vrf 100
 exit
interface enp3s0
 description uplink
 ipv4 address 203.0.113.2/24
 cgnat outside
 no shutdown
 exit
! routing
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254 description upstream
 exit
system
 management
  vrf mgmt
  exit
 exit
```

O exemplo é o da caixa de uma placa só de gerência, que é a do instalador. O endereço da gerência (`192.0.2.10/24`) **não** vai no bloco: ele fica onde o instalador o pôs, e a placa só entra na VRF com ele. Para o SSH responder só na gerência, acrescente `ssh listen-address 192.0.2.10`.

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`   | a sua placa de gerência | em `show hardware`, embaixo de `Reserved for Linux:`, se for só do Linux |
| `vrf mgmt table 100`, `vrf 100` | o nome da VRF e o número da tabela | o número é o mesmo nas duas linhas |
| `192.0.2.1`, `198.51.100.0/24` | o gateway da gerência e a rede de onde você administra a caixa | a rota tem de apontar para um gateway que a placa de gerência alcança |
| `203.0.113.254` | o upstream dos assinantes | a default dos assinantes vai em `router static`, a tabela principal |


:::warning
**Você está mudando o caminho pelo qual chega à caixa.** Aplique com `commit confirmed 10`, abra uma sessão **nova** pelo endereço de gerência e só então confirme com `commit`. Se nada mais alcançar a caixa, em 10 minutos ela desfaz tudo sozinha.

:::


:::info
**O IPFIX por UDP gerado pelo dataplane sai pela tabela principal, sempre**, e não segue a gerência. Um coletor alcançável só pela rede de gerência precisa de rota na tabela principal.

:::

## Como aplicar


1. `configure` e cole o bloco inteiro.
2. `commit check` diz o que falta antes de aplicar (por exemplo, `management vrf mgmt: no such VRF here`).
3. `commit confirmed 10`, uma sessão nova pela gerência, e `commit` para confirmar.
4. `save`, só depois de confirmar: um `save` dentro da janela grava uma mudança ainda não confirmada.

# Como conferir

```
prisma> show running-config
```

* A placa de gerência aparece com `vrf 100`, e o bloco `system` > `management` com `vrf mgmt`.
* Uma conexão **nova** de SSH pelo endereço de gerência abre, e a default dos assinantes (`0.0.0.0/0` para o upstream) está na tabela principal, sozinha.


:::success
A caixa responde por SSH pela VRF de gerência, e o tráfego dos assinantes sai pelo upstream, sem disputar a tabela com a gerência.

:::

# Ver também

* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) — o passo a passo, o que chega e o que sai, e o que sobrevive a um reboot
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — o bloco `vrf` de uma interface
