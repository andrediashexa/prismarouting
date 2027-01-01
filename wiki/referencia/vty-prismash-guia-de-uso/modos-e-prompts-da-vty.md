# Modos e prompts da VTY

Esta página explica em que modo você está e como ler o prompt. Serve para quem está começando na VTY e para quem quer consultar um prompt específico.


:::info
**Em poucas palavras:** o prompt diz o nome da caixa, o modo e o bloco exato em que você está. Cada bloco tem um jeito de entrar e de sair.

:::

# Exemplo comentado

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial]
```

* `prisma>` é o modo operacional: a sessão começa aqui.
* `configure` leva ao modo de configuração; o `>` vira `#` e aparece `[edit]`.
* Cada bloco em que você entra é acrescentado ao prompt, separado por `/`, e o nome dele aparece (`pool residencial`).

# Modos e prompts

| Modo | Prompt | Como entrar | Como sair |
|------|--------|-------------|-----------|
| Operacional | `prisma> ` | é onde a sessão começa | `exit` encerra a sessão |
| Configuração | `prisma# [edit] ` | `configure` | `exit`    |
| NAT  | `prisma# [edit nat] ` | `nat`       | `exit`, `up` ou `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, dentro de `nat` | `exit`, `up` ou `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, dentro de `nat` | `exit`, `up` ou `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <nome>`, dentro de `cgnat`, ou de `nat64`, com `[edit nat / nat64 / pool <nome>]` | `exit` volta para `cgnat` (ou `nat64`); `top` vai ao topo |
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

O **FRR** citado na tabela é o programa de roteamento que roda dentro da caixa (BGP, OSPF, IS-IS).

# Como ler o prompt

* **Ele começa pelo nome da caixa.** Numa caixa com o nome que o instalador dá, ou cujo nome não pôde ser lido, ele é `prisma`, como em todas as telas desta wiki. Depois de `hostname borda-01`, a próxima sessão, e a própria sessão que fez o `commit`, mostra `borda-01> ` e `borda-01# [edit] `.
* **Nomes longos são cortados.** Um nome com mais de 20 caracteres aparece com os 19 primeiros e um `~`.
* **Ele diz o assunto, não só o tipo de bloco.** Um prompt `[edit nat / cgnat / pool]` seria igual numa caixa com vinte pools: diria que você está *num* pool, sem dizer em qual. Por isso o nome aparece: `[edit interface enp2s0]`. Sem isso, uma declaração digitada um bloco depois do pretendido cairia na interface errada, sem aviso.
* **Prompt longo é cortado pelo começo.** O fim é onde a próxima linha vai cair, e é a parte que importa.

# Próximo passo

[Navegar na VTY: show this, top, up e Ctrl-C](/s/wiki/doc/navegar-na-vty-show-this-top-up-e-ctrl-c-Dq3xePuFDX)
