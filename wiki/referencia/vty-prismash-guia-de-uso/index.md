# VTY prismash — guia de uso

`prismash` é a VTY única do Prisma Routing: configura CGNAT **e** roteamento pela mesma interface, com modelo de configuração candidata no estilo Juniper — você edita, revisa e só então aplica com `commit`.

```mermaid
flowchart LR
    O["operacional<br/><code>prisma&gt;</code>"] -->|configure| G["configuração<br/><code>[edit]</code>"]
    G -->|nat| N["nat<br/><code>[edit nat]</code>"]
    N -->|cgnat| C["cgnat<br/><code>[edit nat / cgnat]</code>"]
    C -->|"pool NOME"| P["pool<br/><code>[edit nat / cgnat / pool]</code>"]
    N -->|nat64| N6["nat64<br/><code>[edit nat / nat64]</code>"]
    G -->|"interface NOME"| I["interface<br/><code>[edit interface]</code>"]
    G -->|"router ..."| R["roteamento<br/><code>[edit router ...]</code>"]
    G -->|system| S["sistema<br/><code>[edit system]</code>"]
    S -->|"dataplane · cpu · memory · hardware · logging · management"| SD["<code>[edit system / dataplane]</code>"]
    G -->|policy-options| PO["política<br/><code>[edit policy-options]</code>"]
    G -->|"user NOME"| U["usuário<br/><code>[edit user]</code>"]
    G -->|"snmp-user NOME"| SU["usuário SNMP<br/><code>[edit snmp user]</code>"]
    G -->|pppoe| PP["PPPoE<br/><code>[edit pppoe]</code>"]
    G -->|aaa| AA["AAA<br/><code>[edit aaa]</code>"]
    P -->|exit| C
    C -->|exit| N
    N6 -->|exit| N
    N -->|exit| G
    SD -->|exit| S
    S -->|exit| G
    I -->|exit| G
    R -->|exit| G
    PO -->|exit| G
    U -->|exit| G
    SU -->|exit| G
    PP -->|exit| G
    AA -->|exit| G
    G -->|exit| O
```

## Modos e prompts

| Modo | Prompt | Como entrar | Como sair |
|------|--------|-------------|-----------|
| Operacional | `prisma> ` | é onde a sessão começa | `exit` encerra a sessão |
| Configuração | `prisma# [edit] ` | `configure` | `exit`    |
| NAT  | `prisma# [edit nat] ` | `nat`       | `exit`, `up` ou `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, dentro de `nat` | `exit`, `up` ou `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, dentro de `nat` | `exit`, `up` ou `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <nome>`, dentro de `cgnat` — ou de `nat64`, com `[edit nat / nat64 / pool <nome>]` | `exit` volta para `cgnat` (ou `nat64`); `top` vai ao topo |
| Interface | `prisma# [edit interface enp1s0] ` | `interface <nome>` | `exit`, `up` ou `top` |
| Usuário | `prisma# [edit user joao] ` | `user <nome>` | `exit`, `up` ou `top` |
| Usuário SNMP | `prisma# [edit snmp user nms] ` | `snmp-user <nome>` | `exit`, `up` ou `top` |
| Rotas estáticas | `prisma# [edit router static] ` | `router static` | `exit`, `up` ou `top` |
| Bloco do FRR | `prisma# [edit router bgp 65000] ` | `router bgp <AS>`, `router ospf`, `router ospf6`, `router isis <nome>`, `route-map ...`, `rpki`, `bfd`, `vrf <nome>` | `exit`, `up` ou `top` |
| Sistema | `prisma# [edit system] ` | `system`    | `exit`, `up` ou `top` |
| Placa, núcleos, memória, drivers, log e gerência | `prisma# [edit system / dataplane] ` (o prompt nomeia o nível) | `dataplane`, `cpu`, `memory`, `hardware`, `logging` ou `management`, dentro de `system` | `exit` volta para `system` |
| Política de roteamento | `prisma# [edit policy-options] ` | `policy-options` | `exit`, `up` ou `top` |
| PPPoE | `prisma# [edit pppoe] ` | `pppoe`     | `exit`, `up` ou `top` |
| AAA  | `prisma# [edit aaa] ` | `aaa`       | `exit`, `up` ou `top` |
| RADIUS | `prisma# [edit aaa / radius] ` | `radius`, dentro de `aaa` | `exit` volta para `aaa`; `top` vai ao topo |

**O prompt começa pelo nome da caixa.** Numa caixa com o nome que o instalador dá, ou cujo nome não pôde ser lido, ele é `prisma`, como em todas as telas desta wiki; depois de `hostname borda-01`, a próxima sessão — e a própria sessão que fez o `commit` — mostra `borda-01> ` e `borda-01# [edit] `. Um nome com mais de 20 caracteres aparece com os 19 primeiros e um `~`.

**O prompt nomeia o assunto, não só o tipo de bloco.** `[edit nat / cgnat / pool]` seria o mesmo prompt numa caixa com vinte pools: diria que você está *num* pool sem dizer em qual, que é justamente a pergunta que você tem.

Blocos aninhados aparecem com o mais interno por último, separados por `/`, para que dê para ver o que contém o quê. Um prompt longo demais é truncado pelo começo — o fim é onde a próxima linha vai cair, e é a metade que vale o espaço.

**Ctrl-C nunca encerra a sessão.** No prompt, ele descarta a linha que estava sendo digitada e mostra um prompt novo. Durante um comando, ele interrompe o comando e devolve o prompt. A exceção é enquanto um `commit`, um `rollback` ou uma carga de configuração está sendo aplicado: ali o Ctrl-C é ignorado. A tela mostra `^C`, e o commit termina e diz o que fez, porque uma configuração aplicada pela metade é pior do que uma demorada. Para sair, `exit` ou Ctrl-D.

`**commit**` **vale em qualquer nível**, inclusive dentro de um pool, de uma conta e de um usuário SNMP. Depois dele você continua no mesmo bloco; se a candidata aplicada não tem mais aquele bloco, a caixa leva você de volta a `[edit]` e diz isso.

## Onde eu estou, e o que já digitei aqui

```
show this
```

Mostra a configuração da hierarquia em que você está, na **candidata** — dentro de um pool, o pool; dentro de uma interface, o bloco inteiro dela (endereços, MTU, VLAN, lado do CGNAT, VRRP e as linhas do roteamento); dentro de `system` ou de `dataplane`, aquele nível; no topo do modo de configuração, a candidata inteira.

## Andar na hierarquia: `top` e `up`

Duas palavras movem você **dentro** do modo de configuração, sem sair dele e sem mexer na candidata:

| Palavra | O que faz |
|---------|-----------|
| `top`   | vai para a raiz do modo de configuração, de qualquer profundidade |
| `up`    | sobe um nível |
| `up <n>` | sobe `n` níveis |

```
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/10
prisma# [edit nat / cgnat / pool residencial] top
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000] address-family ipv4 unicast
prisma# [edit ...r bgp 65000 / address-family ipv4 unicast] up
prisma# [edit router bgp 65000] top
prisma# [edit]
```

**Nenhuma das duas sai do modo de configuração.** A candidata continua, o modo de configuração continua, e você fica onde disse. Um pool, uma interface, uma conta e um bloco do FRR contam **um nível cada** — e por isso `up` serve para todos.

**Subir mais níveis do que existem é recusado, não aparado.** Sair de mais níveis do que você pediu deixa você num lugar que não digitou, e a próxima declaração cai ali:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

Os comandos do VTY e a descoberta deles têm página própria:

| Página | O que traz |
|--------|------------|
| [Comandos do VTY: operacional, configuração e mudança em massa](/s/wiki/doc/comandos-do-vty-operacional-configuracao-e-mudanca-em-massa-OGgvClehwA) | os comandos de cada modo, `replace pattern` e `rename` |
| [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1) | o `?`, as abreviações, e as conferências feitas na hora em que se digita |

## O ciclo de trabalho

```
configure                    entra em configuração
  ... edições ...            alteram a candidata, não a máquina
show configuration compare   o que mudaria
commit check                 valida sem aplicar
commit                       aplica
exit                         volta ao operacional
save                         grava em disco para sobreviver ao boot
```

**Nada do que você edita chega ao equipamento antes do** `**commit**`**.** Editar é seguro; aplicar é o passo consciente.

E `commit` **não** grava em disco — quem faz isso é `save`. Uma configuração commitada mas não salva desaparece no próximo boot. São dois passos porque são duas decisões diferentes: *"passe a valer agora"* e *"continue valendo depois de reiniciar"*.

## Blocos com página própria

Os blocos que têm muitas declarações estão documentados à parte, cada um com a tabela completa do que aceita:

| Bloco | Página |
|-------|--------|
| `interface <nome>` — endereços, VLAN, VRF, MTU, MAC, lado do CGNAT, VRRP, OSPF e IS-IS na interface, loopbacks, bundles | [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) |
| `pool <nome>`, dentro de `nat` > `cgnat` | [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) |
| o nível `cgnat` — logging, timeouts globais, memória | [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) |
| `router bgp`, `rpki` | [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) |
| `policy-options` — listas, `policy-statement` e termos, aplicados no BGP, no OSPF e IS-IS e no que vai para a tabela de encaminhamento | [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) |
| `pppoe` — interfaces de acesso, endereços, limites, sessões | [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) |
| `aaa` > `radius` — servidores RADIUS, failover, Disconnect e CoA | [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) |

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — a VTY aplicada do começo ao fim
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — endereços, VLAN, VRF e o resto do bloco de interface
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — campo a campo, e quais derrubam sessão
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, peer groups, famílias de endereço, política e RPKI
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — rotas estáticas, IGPs, contas e o agente SNMP
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — aplicar, desfazer e gravar
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — tudo que a caixa mostra
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — tarefas prontas, sem precisar montar do zero
