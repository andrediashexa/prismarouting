# BGP: aviso de sessão eBGP sem maximum-prefix

Esta página explica o aviso que o `commit` mostra quando uma sessão eBGP não tem `maximum-prefix`, por que ele existe e quando ele não aparece.


:::info
**Em poucas palavras:** sem `maximum-prefix`, um vizinho que vaza a tabela inteira enche a caixa até a memória acabar. A caixa **avisa, nunca recusa**, e avisa uma vez só, para a mudança que criou a situação. Sessões iBGP ficam de fora.

:::

# O aviso

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

Para resolver, a própria mensagem sugere a linha: `neighbor 200.150.0.2 maximum-prefix 10000`, que derruba a sessão (e não a caixa) acima de 10.000 prefixos.

# Por que existe

Um vizinho que vaza a tabela inteira dentro de um equipamento dimensionado para alguns milhares de rotas derruba o equipamento. O BGP **não impede nada por padrão**: o roteamento aceita cada prefixo que o vizinho mandar até a memória acabar. `maximum-prefix` é a única sentença que derruba a sessão em vez do equipamento.

# Por que é só aviso

A escolha é de quem opera. Um route server, um cliente cuja tabela se conhece pequena e um enlace de laboratório rodam sem limite de propósito.

# Quando o aviso aparece, e quando não

* **Fala uma vez.** O aviso sai pelos vizinhos que **esta mudança** coloca nesse estado. Uma caixa com três trânsitos deliberadamente sem limite carregaria três avisos em todo commit que fizesse pelo resto da vida, e alarme que está sempre ligado é alarme que ninguém lê.
* **iBGP fica de fora**, por decisão: do outro lado está um equipamento do mesmo operador, a tabela é a que este AS já decidiu carregar, e um limite ali dispara quando a rede cresce e não quando alguém vaza. Vale para `remote-as` igual ao AS da própria estrofe e para `remote-as internal`.
* **No peer group, cobre todos os membros.** Um `maximum-prefix` no grupo é onde quem tem seis trânsitos põe o limite uma vez só.
* `maximum-prefix-out` **não cobre**: aquela sentença limita o que **esta** caixa anuncia, que é outro assunto.
* **Numa VRF**, o AS local é o do bloco: o mesmo AS vizinho pode ser eBGP num bloco e iBGP em outro, e o aviso segue isso.

# Ver também

* [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) — a página que reúne este assunto
* [BGP: comandos do router bgp e do vizinho](/s/wiki/doc/bgp-comandos-do-router-bgp-e-do-vizinho-JdPaV8Fkxv) — a sintaxe de `maximum-prefix`
