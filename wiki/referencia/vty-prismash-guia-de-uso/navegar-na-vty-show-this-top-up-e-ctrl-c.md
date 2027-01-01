# Navegar na VTY: show this, top, up e Ctrl-C

Esta página mostra como ver o que você já digitou no nível atual e como andar entre os níveis da configuração sem se perder nem sair dela.


:::info
**Em poucas palavras:** `show this` mostra o nível atual na candidata. `top` vai para a raiz, `up` sobe um nível, `exit` sai do nível. `commit` funciona em qualquer nível, e Ctrl-C nunca encerra a sessão.

:::

# Exemplo comentado

Você entra num pool, volta ao topo, entra no BGP e sobe um nível de cada vez:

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

Repare no prompt: ele mostra cada bloco aninhado, separado por `/`, e o mais interno por último. Quando fica longo demais, ele é cortado pelo começo (`...r bgp 65000`).

# Onde estou e o que já digitei: `show this`

```
show this
```

Mostra a configuração do nível em que você está, na **candidata**:

| Onde você está | O que aparece |
|----------------|---------------|
| dentro de um pool | o pool        |
| dentro de uma interface | o bloco inteiro dela: endereços, MTU, VLAN, lado do CGNAT, VRRP e as linhas do roteamento |
| dentro de `system` ou de `dataplane` | aquele nível  |
| no topo do modo de configuração | a candidata inteira |

# Andar na hierarquia: `top` e `up`

Estas palavras movem você **dentro** do modo de configuração. Elas não saem dele e não mexem na candidata.

| Palavra | O que faz |
|---------|-----------|
| `top`   | vai para a raiz do modo de configuração, de qualquer profundidade |
| `up`    | sobe um nível |
| `up <n>` | sobe `n` níveis |

Um pool, uma interface, uma conta e um bloco do FRR contam **um nível cada**. Por isso `up` serve para todos.

**Subir mais níveis do que existem é recusado.** A caixa não "apara" o pedido, porque subir menos ou mais do que você pediu deixa você num lugar que não digitou, e a próxima declaração cairia ali:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

# `commit` em qualquer nível

`**commit**` **vale em qualquer nível**, inclusive dentro de um pool, de uma conta e de um usuário SNMP. Depois dele você continua no mesmo bloco. Se a candidata aplicada não tem mais aquele bloco, a caixa leva você de volta a `[edit]` e avisa.

# Ctrl-C nunca encerra a sessão

| Quando você aperta Ctrl-C | O que acontece |
|---------------------------|----------------|
| no prompt                 | descarta a linha que estava sendo digitada e mostra um prompt novo |
| durante um comando        | interrompe o comando e devolve o prompt |
| durante um `commit`, um `rollback` ou uma carga de configuração | é ignorado: a tela mostra `^C`, e o commit termina e diz o que fez |

O último caso é de propósito: uma configuração aplicada pela metade é pior do que uma demorada. Para sair da sessão, use `exit` ou Ctrl-D.

# Ver também

* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh): a visão geral da VTY
* [Modos e prompts da VTY](/s/wiki/doc/modos-e-prompts-da-vty-oAlqKgpCd6): a tabela de modos e prompts
* [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1): o que digitar em cada nível
