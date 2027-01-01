# Comandos do modo operacional

Esta página lista os comandos do modo operacional (`prisma>`), o modo em que a sessão começa. Use para ver o estado da caixa, encerrar sessões, aplicar revisões antigas, atualizar e reiniciar.


:::info
**Em poucas palavras:** quase tudo aqui só lê. Os comandos que mexem na caixa (encerrar sessões, reiniciar, atualizar) dizem quem pode usá-los e, nos mais pesados, avisam o custo antes de agir.

:::

# Exemplo comentado

```
prisma> ping 8.8.8.8
prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

Você testa o alcance (qualquer conta pode). Se precisar mudar algo, digita `configure`. Ao terminar, `save` grava a configuração em vigor em disco.

# Entrar em configuração, ver e monitorar

| Comando | O que faz |
|---------|-----------|
| `configure` | entra no modo de configuração |
| `show ...` | exibe informação (ver a página de comandos `show`) |
| `monitor interface [<nome>] [interval <segundos>]` | o tráfego de cada interface como gráfico ao vivo, até `q` (ver a página de comandos `show`) |
| `monitor log [...]` | o registro de eventos da caixa conforme é escrito, até Ctrl-C, com os filtros do `show log` |
| `monitor cgnat logging [...]` | cada evento de bloco que o CGNAT exporta, em palavras, conforme sai; filtra por `subscriber`, `public`, `event`, `pool`, e `raw` mostra também a forma que vai no fio |
| `test policy <política> [route\|rib] <prefixo>` | passa uma rota para aquele prefixo pelos termos de uma política de `policy-options` e diz qual termo a decide, antes de a política ser aplicada em algum lugar; com `route`, uma rota descrita com os atributos dela; com `rib`, uma rota que a caixa tem |

# Testar alcance

| Comando | O que faz |
|---------|-----------|
| `ping <host>` | manda echo requests e mostra o que voltou. Aceita `count <n>` e `source <endereço>` |
| `traceroute <host>` | o caminho até um host, uma linha por salto. Aceita `count <n>` (teto de saltos) e `source <endereço>` |
| `mtr <host>` | pinga todos os saltos do caminho e imprime um relatório. Aceita `count <n>` (ciclos) e `source <endereço>` |

Detalhes, limites e recusas: [Testar alcance: ping, traceroute e mtr](/s/wiki/doc/testar-alcance-ping-traceroute-e-mtr-lwIaLrxdYo).

# Reiniciar sessões e zerar contadores

| Comando | O que faz | Quem pode |
|---------|-----------|-----------|
| `clear bgp <vizinho> [soft [in\|out]]` | reinicia uma sessão BGP; `soft` reaplica a política sem derrubar a sessão | só administradores |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | refaz o processo OSPF inteiro (toda adjacência cai junto) ou uma adjacência |           |
| `clear isis adjacency [<system-id>]` | refaz as adjacências IS-IS, todas ou uma |           |
| `clear interface counters [<interface>]` | zera os contadores de uma interface, ou de todas, no plano de dados | só administradores |
| `clear cgnat subscriber <A.B.C.D>` | encerra todas as sessões de um assinante. O bloco de portas dele não volta na hora: fica reservado pelo hold-down (um tempo de espera) e é liberado depois, com o registro de liberação no log, como numa expiração | operadores de CGNAT também podem |
| `clear nat64 subscriber <endereço-IPv6>` | o mesmo, para um assinante NAT64, por qualquer endereço do prefixo dele |           |
| `clear pppoe session <id>` / `user <nome>` / `address <A.B.C.D>` / `all` | encerra uma sessão PPPoE, as de um usuário, a de um endereço, ou todas; os assinantes discam de novo |           |

# Revisões e disco

| Comando | O que faz |
|---------|-----------|
| `rollback <0-19>` | carrega uma revisão commitada na candidata |
| `save`  | grava a configuração em vigor em disco |
| `clear configuration pending` | abre mão do que o boot deixou esperando por uma placa que a caixa não tem, para que o `save` volte a gravar (ver *Commit, rollback e save*) |

# Sistema

| Comando | O que faz |
|---------|-----------|
| `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` | atualizar, reiniciar, desligar e instalar: ver [Comandos de sistema: atualizar, reiniciar e desligar](/s/wiki/doc/comandos-de-sistema-atualizar-reiniciar-e-desligar-pjb98FLbjp) |
| `exit`  | encerra a sessão |

# Ver também

* [Comandos do VTY: operacional, configuração e mudança em massa](/s/wiki/doc/comandos-do-vty-operacional-configuracao-e-mudanca-em-massa-OGgvClehwA): a visão geral
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4)
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA)
