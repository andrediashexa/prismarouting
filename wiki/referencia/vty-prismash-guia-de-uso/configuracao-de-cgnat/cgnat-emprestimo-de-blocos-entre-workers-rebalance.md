# CGNAT: empréstimo de blocos entre workers (rebalance)

Esta página explica o `rebalance`: quando um worker fica sem blocos num pool BPA, ele pode pegar emprestado da fatia de outro. Leia antes de ligar: ele vem desligado por um motivo medido.


:::info
**Em poucas palavras:** ligue o `rebalance` só quando `show cgnat blocks` mostrar um worker recusando assinantes ao lado de outro com blocos livres. Se todas as fatias estão cheias, o problema é capacidade, e o `rebalance` não resolve.

:::

# O problema que ele resolve

Num pool BPA, o pool é repartido em **fatias**, uma por worker (um núcleo do processador que encaminha pacotes). Cada worker entrega blocos só da sua fatia, e um assinante cai sempre no mesmo worker.

Por isso um assinante pode ser recusado enquanto a fatia de outro worker ainda tem blocos livres. Com `rebalance enable`, a caixa empresta um bloco livre de uma fatia para outra. Ela faz isso no ciclo de um segundo em que já expira os blocos ociosos: o assinante recusado é atendido na tentativa seguinte, cerca de um segundo depois.

# Exemplo

```
prisma# [edit nat / cgnat] rebalance enable
prisma# [edit nat / cgnat] commit
```

| Comando (em `nat` > `cgnat`) | O que faz |
|--------------------------|-----------|
| `rebalance enable`       | liga o empréstimo de blocos entre fatias |
| `rebalance disable`      | desliga; os blocos já emprestados ficam onde estão |

# Por que vem desligado

É medição, não cautela. Os números da bancada:

* **Carga desigual entre três workers, ligado:** a fatia lotada passou de 13-15% das sessões sem atendimento para 0,4%. Em troca, 7-9% das sessões das fatias que emprestam foram recusadas de início (atendidas depois de 6-9 segundos, na mediana) e cerca de 1% ficou sem atendimento.
* **Carga equilibrada, com folga:** ele emprestou blocos nos picos e deixou 4 a 6 sessões sem atendimento em cerca de mil, contra 1 a 2 desligado.
* **Carga equilibrada, com todas as fatias cheias:** só mudou de worker a falta, e a caixa atendeu de 0,7% a 2,7% menos.

# Quando ligar

Ligue quando o seu pool dinâmico recusa assinantes enquanto `show cgnat blocks` mostra blocos livres na fatia de outro worker. Quando todas as fatias estão cheias, a resposta é capacidade: veja [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u).

# Como ele se comporta na configuração

É uma configuração como qualquer outra:

* aparece no `show running-config` enquanto está ligado;
* o `save` grava, e o `rollback` desfaz;
* a caixa aplica de novo depois de um reboot e depois de `system dataplane restart`.

# Como saber se deu certo

`show cgnat blocks` começa pelo estado. Desligado, a linha é:

```
rebalance off: a worker serves its subscribers from its own slice only
```

Numa caixa com um worker só, a linha diz `rebalance on, and idle`: não há outra fatia de onde pegar emprestado.

# Ver também

* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — a visão geral
