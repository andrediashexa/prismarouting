# BNG PPPoE com RADIUS e CGNAT

Este exemplo põe o Prisma Routing no lugar do concentrador PPPoE. O assinante disca na VLAN 100, é autenticado no seu RADIUS, recebe o plano de banda e sai para a internet traduzido pelo CGNAT.


:::info
**Em poucas palavras:** a caixa vira **BNG** (o equipamento que termina as conexões dos assinantes). Ela pergunta ao RADIUS se cada usuário vale, entrega um endereço interno e aplica o plano; o CGNAT traduz esse endereço na saída.

:::

# O cenário

* **PPPoE** é a "discagem" do CPE: ele abre uma sessão com usuário e senha.
* **RADIUS** é o servidor que guarda usuários, senhas e planos; ele também recebe o **Accounting** (o registro de início e fim de cada sessão).

Observe que a porta de acesso não tem endereço IP: cada sessão PPPoE vira uma interface própria e entra no CGNAT sozinha.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede de acesso"]
        C["CPE do assinante<br/><small>disca PPPoE na VLAN 100</small>"]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    R[("RADIUS<br/><small>192.0.2.10 e .11</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "sessão PPPoE (enp1s0.100)" --> P
    P -. "Access-Request e Accounting" .-> R
    P -- "tráfego traduzido (enp2s0)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

E esta é a conversa de uma discagem, do pedido à navegação:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as CPE do assinante
    participant P as Prisma
    participant R as RADIUS
    A->>P: Quero conectar (PPPoE)
    P->>R: Este usuário e senha valem?
    R-->>P: Sim, e use este plano (e talvez este endereço)
    P-->>A: Conectado, este é seu endereço interno
    P->>R: Accounting-Start: a sessão começou
    A->>P: Navega na internet
    Note over P: O CGNAT traduz pelo pool que contém o endereço da sessão
```

A sessão é ligada ao pool cujo `prefix-inside` contém o endereço que ela recebeu.

# A configuração completa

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

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` e `enp1s0.100` | A placa virada para a OLT e a subinterface da VLAN 100. Sem endereço IP e sem `cgnat inside` |
| `interface enp2s0` | O lado de fora, para o upstream (`cgnat outside`) |
| `nat` > `cgnat` > `pool assinantes-pppoe` | O pool determinístico que traduz os endereços entregues às sessões |
| `aaa` > `radius` | Os dois servidores RADIUS com o segredo e a ordem (`priority`); `mode failover` usa o segundo só se o primeiro falhar; `nas-identifier` é o nome com que a caixa se apresenta |
| `pppoe` | Onde ouvir (`interface enp1s0.100`), o gateway das sessões, a faixa de endereços, os DNS, o MSS e o plano padrão (`rate-limit default 20M/10M`) |
| `router static` | A saída pelo upstream e a rota `blackhole` do pool, que dá algo para anunciar |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`, `vlan 100` | A placa virada para a OLT e a tag que os CPEs mandam | Todas as interfaces de acesso ficam na **mesma** placa; sem tag, use a própria `enp1s0` em `pppoe` |
| `100.64.0.1` e a faixa `address-pool` | Um endereço da caixa e a faixa para quem o RADIUS não manda `Framed-IP-Address` | Tudo isso tem de estar dentro de um `prefix-inside`, ou o `commit` recusa |
| `192.0.2.10`, `.11` e o segredo | Os seus servidores RADIUS e o segredo de verdade | A caixa tem de estar cadastrada no RADIUS como cliente (NAS) com o mesmo segredo |
| `20M/10M`  | O plano de quem o RADIUS não manda plano | O plano de cada um vem do RADIUS, em `Prisma-Rate-Limit-Down` e `-Up`, em kbit/s |
| `dns`      | Os seus resolvedores | Até dois |


:::warning
**Toda mudança no bloco** `**pppoe**` **derruba todas as sessões**: o plano de controle reinicia e os CPEs discam de novo. Em produção, mexa nele numa janela. Mudar só o `aaa` não derruba ninguém, exceto o primeiro servidor configurado.

:::


:::warning
**Sem um coletor de syslog, o histórico de sessões, que diz quem tinha cada endereço interno, fica só dentro da caixa.** Configure o coletor antes de pôr assinantes de verdade.

:::

# Como aplicar


1. Entre em `configure` e cole o bloco inteiro. Só uma conta `prisma-admin` (ou `root`) altera `pppoe` e `aaa`.
2. Rode `commit check`: ele diz o que o `commit` recusaria, antes de aplicar qualquer coisa. Depois rode `commit`.
3. Rode `save` para gravar em disco.

# Como saber se deu certo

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
