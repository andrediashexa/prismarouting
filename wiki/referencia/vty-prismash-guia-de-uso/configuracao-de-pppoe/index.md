# Configuração de PPPoE

Esta página é a porta de entrada da referência de PPPoE no `prismash`. Ela é para quem vai usar a caixa como **BNG**: o concentrador onde os roteadores dos assinantes (os CPEs) discam PPPoE, são autenticados no seu RADIUS e saem para a internet.


:::info
**Em poucas palavras:** o bloco `pppoe` diz onde a caixa atende e que endereços entrega; o bloco `aaa` > `radius` diz quem autentica. A caixa termina cada sessão, limita a banda dela e traduz o tráfego pelo CGNAT, como faz com um assinante atrás de uma interface `inside`.

:::

É a primeira vez? Siga [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs), que vai na ordem, da porta de acesso ao primeiro assinante. Esta página e as filhas são a **referência**: o que cada declaração faz, o que a caixa recusa e como ler as sessões.

# Os termos desta página

* **PPPoE** é o jeito de o CPE "discar" para o provedor por cima da rede Ethernet: ele pede uma sessão, se identifica com usuário e senha e recebe um endereço.
* **RADIUS** é o servidor que confere usuário e senha e diz o plano de cada assinante. Ele também recebe a **contabilização** (accounting): o aviso de que a sessão começou, quantos bytes passou e quando acabou.
* **Plano de controle PPPoE** é o programa da caixa que conversa com os CPEs e com o RADIUS. O encaminhamento dos pacotes fica no **dataplane**, a parte da caixa que move o tráfego.

# Como uma sessão sobe

Observe no diagrama quem fala com quem: o CPE só conversa com o Prisma, e o Prisma é quem pergunta ao RADIUS.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Assinante (CPE)
    participant P as Prisma
    participant R as RADIUS
    A->>P: Procuro um concentrador (PADI)
    P-->>A: Estou aqui, sou o prisma-routing (PADO)
    A->>P: Meu usuário e senha (PAP, CHAP ou MS-CHAPv2)
    P->>R: Este usuário vale? (Access-Request)
    R-->>P: Vale: este endereço e este plano (Access-Accept)
    P-->>A: Conectado: seu endereço, gateway e DNS
    P->>R: A sessão começou (Accounting-Start)
    loop a cada interim-interval
        P->>R: Bytes da sessão até agora (Interim)
    end
    Note over P: o tráfego IPv4 da sessão sai pelo CGNAT
    P->>R: A sessão caiu (Accounting-Stop)
```

# Um exemplo completo

Dois servidores RADIUS (o de `priority 1` é tentado primeiro) e uma porta de acesso que entrega endereços de `100.64.0.0/10`:

```
prisma> configure
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
prisma# [edit] commit
```

O que cada parte faz:


1. `aaa` > `radius` > `server ...`: cadastra os servidores que autenticam e recebem a contabilização.
2. `interface enp2s0`: a porta onde os CPEs discam.
3. `gateway 100.64.0.1`: o endereço da caixa em cada sessão.
4. `address-pool ...`: a faixa de onde sai o endereço de quem o RADIUS não manda um.
5. `dns 8.8.8.8`: o resolvedor entregue ao CPE.
6. `commit`: gera a configuração do plano de controle PPPoE a partir da candidata e a põe no ar.

Como todo o resto, a mudança entra no `rollback`, no `commit confirmed` e na trilha de auditoria. Os arquivos que o plano de controle lê são gerados pela caixa e reescritos a cada commit: não os edite à mão.


:::warning
**Toda mudança no bloco** `pppoe` **reinicia o plano de controle PPPoE: todas as sessões caem** e os CPEs discam de novo. O encaminhamento dos outros assinantes, o roteamento e a VTY não são afetados.

Uma mudança só no `aaa` > `radius` (um servidor a mais, outro modo, outro tempo) **não derruba ninguém**: o plano de controle relê a configuração do RADIUS com as sessões de pé. Há duas exceções, que reiniciam: o **primeiro** servidor (o PPPoE passa de usuários locais para RADIUS) e o `dynamic-authorization`.

:::

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [PPPoE: as declarações do bloco pppoe](/s/wiki/doc/pppoe-as-declaracoes-do-bloco-pppoe-mobTJsOZ8X) | Cada declaração do bloco `pppoe`, o que ela faz e o valor padrão |
| [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki/doc/pppoe-servidores-radius-aaa-radius-dxJW14La8r) | Os servidores, failover e round-robin, a contabilização e os segredos |
| [PPPoE: o que o commit recusa](/s/wiki/doc/pppoe-o-que-o-commit-recusa-bai7HUtjjz) | Cada configuração que a caixa não aceita, e por quê |
| [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) | O plano de banda, fila ou descarte, IPv6, Disconnect e CoA |
| [PPPoE: sessões, histórico e registro](/s/wiki/doc/pppoe-sessoes-historico-e-registro-CGJk9noa0f) | Ver e derrubar sessões, quem tinha cada endereço e o `show log` |


:::info
**O que ainda não existe:** QinQ e alta disponibilidade das sessões. Uma sessão é sempre IPv4 com IPv6 opcional: só IPv6 não existe. O shaper tem uma fila por sessão, não uma por conexão: um UDP acima do plano faz o resto do tráfego do próprio assinante esperar.

:::

# Como saber se deu certo

```
prisma> show pppoe summary
prisma> show pppoe sessions
```

* O `show pppoe summary` deve dizer `running` e contar as sessões ativas.
* Cada assinante que discou aparece em `show pppoe sessions` com o endereço que recebeu.
* No seu RADIUS, cada sessão deixa um Accounting-Start, as atualizações intermediárias com os bytes da sessão e, ao cair, um Accounting-Stop.

# Ver também

* [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs) — a primeira vez, na ordem, da porta de acesso ao primeiro assinante
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — o pool que traduz as sessões
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o `prefix-inside` que cobre os endereços das sessões
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a sub-interface com a VLAN de acesso
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como aplicar o que foi configurado aqui
