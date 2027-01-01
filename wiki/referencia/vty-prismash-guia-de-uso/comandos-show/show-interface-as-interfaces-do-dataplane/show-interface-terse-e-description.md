# show interface terse e description

Esta página mostra as duas listas curtas de interfaces: `terse`, que separa o estado configurado do estado do cabo, e `description`, que diz para que cada porta serve. Use quando algo está errado e você precisa saber, de relance, se a porta caiu ou se alguém a derrubou.


:::info
**Em poucas palavras:** `Admin` é o que alguém configurou; `Link` é o que o cabo está fazendo. up/down é o cabo, o transceiver ou o outro lado. down/down é `shutdown`. A caixa nomeia no fim as interfaces configuradas up com enlace down.

:::

# `show interface terse`: administrativo e enlace, separados

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| Coluna | O que significa |
|--------|-----------------|
| `Admin` | O estado que alguém configurou |
| `Link` | O que o enlace está fazendo |
| `Proto` | `inet` para IPv4, `inet6` para IPv6 |
| `Local` | O endereço      |

## Como ler `Admin` e `Link`

| `Admin` | `Link` | O que é |
|-------|------|---------|
| `up`  | `up` | Normal  |
| `up`  | `down` | **É o cabo, o transceiver ou o outro lado**: a configuração está de pé |
| `down` | `down` | Alguém digitou `shutdown` |

**Por que duas colunas.** São dois fatos, e a diferença entre eles é o defeito. Uma coluna só de "estado" não distingue *alguém aplicou* `shutdown` de *a fibra foi cortada*, e essa é justamente a listagem que se abre quando algo está errado. Por isso a caixa também nomeia, no fim, as interfaces configuradas up cujo enlace está down: é a conclusão da tabela, dita sem precisar ser procurada.

## Sub-interfaces e vários endereços

* **Sub-interface:** não é hardware, e o dataplane não reporta enlace para ela. O enlace dela é o **do pai**, e é isso que a coluna mostra. As portas de assinante de um provedor são todas sub-interfaces, e uma coluna vazia justamente nelas não serviria para nada.
* **Um endereço por linha:** uma interface com IPv4 e IPv6 aparece em duas linhas, com `inet` e `inet6` na coluna `Proto`, e o nome escrito uma vez só.

# `show interface description`: para que cada porta serve

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

* A última linha conta quantas interfaces têm descrição.
* A descrição se escreve com `description <texto>` dentro de `interface <nome>`.
* Ela fica guardada como a **etiqueta da interface no próprio dataplane**, com espaços e tudo. Sobrevive a um restart da VTY e diz a mesma coisa a quem consultar o dataplane por outro caminho.
* A coluna vem ao lado de `Admin` e `Link` de propósito: a pergunta *"o que é essa porta?"* quase nunca vem sozinha. Vem junto de *"e ela está funcionando?"*.

# Ver também

* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a visão geral
* [Interface: shutdown e no](/s/wiki/doc/interface-shutdown-e-no-lbertlxtpI) — o que `shutdown` derruba
