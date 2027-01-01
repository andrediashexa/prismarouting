# show log: ações e reinícios

Esta página mostra o que o `show log` registra quando alguém age na caixa e como ele guarda a causa de cada reinício. Use para responder "quem mudou isso?" e "por que o dataplane reiniciou?".


:::info
**Em poucas palavras:** cada commit, rollback, atualização e reinício pedido fica no registro, com quem e de onde. Uma partida do dataplane ou do roteamento que ninguém pediu sai como `unexpected`, em nível `warning`: é essa que vale investigar.

:::

# Exemplo

```
prisma> show log since 1d source vty | match rollback
```

Este comando mostra os rollbacks feitos pela VTY no último dia. Cada linha diz quem fez e de onde, como `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)`.

# O que é registrado

| Evento | Exemplo |
|--------|---------|
| commit, com comentário e janela de confirmação | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback aplicado | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmado ou vencido | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| reinício, atualização, reboot e desligamento pedidos | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| atualização concluída | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| o boot | `the box booted; the reason recorded: system reboot by ana` |
| cada partida do dataplane e do roteamento, **com a causa** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

# A causa de um reinício

**A causa é registrada antes do reinício.**


1. Quem pede (`system dataplane restart`, `system upgrade`, `system reboot`, pela VTY ou pela API) escreve o pedido primeiro.
2. Quando a caixa vê o dataplane ou o roteamento de pé de novo, ela procura o pedido mais recente antes daquela partida.
3. Esse pedido vira a causa da partida no registro.

**Sem pedido, e longe do boot**, a partida sai como `unexpected`, em nível `warning`. Quer dizer que **ninguém pediu**, e é isso que vale investigar. O arquivo `/var/log/prisma-routing/why-the-dataplane-stopped` costuma dizer o resto.

Uma caixa que acabou de chegar à 0.151.14 não sabe a causa das partidas anteriores a ela, e não inventa.

# Próximo passo

* [show log: o que a caixa vê acontecer](/s/wiki/doc/show-log-o-que-a-caixa-ve-acontecer-bHj6bnlEBo) — enlaces, sessões e o resto que a caixa observa
