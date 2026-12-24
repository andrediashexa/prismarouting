# BNG PPPoE com RADIUS e CGNAT

O Prisma Routing no lugar do concentrador PPPoE: o assinante disca na VLAN 100, é autenticado no seu RADIUS, recebe o plano de banda e sai pela internet traduzido pelo CGNAT.

## O que você vai montar

```mermaid
flowchart LR
    C["CPE do assinante<br/>disca PPPoE"] -->|"enp1s0.100 · acesso<br/>VLAN 100"| B["Prisma Routing<br/>BNG + CGNAT<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"Access-Request<br/>Accounting"| R[("RADIUS<br/>192.0.2.10 e .11")]
    U --> I["Internet"]
```

A porta de acesso não leva endereço IP nem `cgnat inside`: cada sessão PPPoE vira uma interface e é ligada ao CGNAT sozinha, pelo pool cujo `prefix-inside` contém o endereço que ela recebeu.

## A configuração completa

```
interface enp1s0
 description acesso-olt
 no shutdown
 exit
interface enp1s0.100
 vlan 100
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool assinantes-pppoe
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
aaa
 radius
  server 192.0.2.10 secret troque-este-segredo priority 1
  server 192.0.2.11 secret troque-este-segredo priority 2
  mode failover
  nas-identifier bng-centro
  exit
 exit
pppoe
 interface enp1s0.100
 gateway 100.64.0.1
 address-pool 100.64.0.10-100.64.3.250
 dns 192.0.2.53
 dns 192.0.2.54
 tcp-mss 1452
 rate-limit default 20M/10M
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool assinantes-pppoe
 exit
```

O pool público ainda precisa chegar à internet: anuncie `203.0.113.0/28` em BGP como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq), ou peça ao upstream uma rota estática para ele.

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`, `vlan 100` | a placa virada para a OLT e a tag que os CPEs mandam | todas as interfaces de acesso ficam na **mesma** placa; sem tag, use a própria `enp1s0` em `pppoe` |
| `100.64.0.1` e a faixa `address-pool` | um endereço da caixa e a faixa para quem o RADIUS não manda `Framed-IP-Address` | tudo isso tem de estar dentro de um `prefix-inside`, ou o `commit` recusa |
| `192.0.2.10`, `.11` e o segredo | os seus servidores RADIUS e o segredo de verdade | a caixa tem de estar cadastrada no RADIUS como cliente (NAS) com o mesmo segredo |
| `20M/10M`  | o plano de quem o RADIUS não manda plano | o plano de cada um vem do RADIUS, em `Prisma-Rate-Limit-Down` e `-Up`, em kbit/s |
| `dns`      | os seus resolvedores | até dois |


:::warning
**Toda mudança no bloco** `**pppoe**` **derruba todas as sessões**: o plano de controle reinicia e os CPEs discam de novo. Em produção, mexa nele numa janela. Mudar só o `aaa` não derruba ninguém, exceto o primeiro servidor configurado.

:::


:::warning
**Sem um coletor de syslog, o histórico de sessões, que diz quem tinha cada endereço interno, fica só dentro da caixa.** Configure o coletor antes de pôr assinantes de verdade.

:::

## Como aplicar


1. `configure` e cole o bloco inteiro. Só uma conta `prisma-admin` (ou `root`) altera `pppoe` e `aaa`.
2. `commit check` diz o que o `commit` recusaria, antes de aplicar qualquer coisa; depois `commit`.
3. `save` grava em disco.

# Como conferir

```
prisma> show pppoe summary
prisma> show pppoe sessions
prisma> show cgnat subscriber 100.64.0.10
```

* `show pppoe summary` mostra `control plane` `running`, a interface de acesso e cada servidor RADIUS, nenhum `failed`.
* `show pppoe sessions` lista uma sessão por linha, com usuário, endereço e plano. A que ainda autentica mostra `start`.
* `show cgnat subscriber` com o endereço da sessão mostra o bloco de portas depois que o assinante navega.


:::success
Um CPE de teste disca, aparece em `show pppoe sessions` com endereço e plano, navega pelo endereço público do pool, e o RADIUS recebe o Accounting-Start.

:::

# Ver também

* [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs) — este cenário em passos, com IPv6, CoA e o histórico de sessões
* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — cada linha do bloco `pppoe`
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — quem tinha o endereço, e como provar
