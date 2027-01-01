# BGP: clear e manutenção sem derrubar tráfego

Esta página mostra como reiniciar uma sessão BGP e como tirar a caixa do caminho do tráfego antes de uma manutenção, sem que os clientes sintam a queda.


:::info
**Em poucas palavras:** `clear bgp <endereço>` reinicia a sessão (exige conta de administrador). `bgp graceful-shutdown` faz o tráfego escoar para outros caminhos antes da manutenção; `no bgp graceful-shutdown` desfaz.

:::

# `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

| Comando | O que faz |
|---------|-----------|
| `clear bgp <endereço>` | Reinicia a sessão e pega as rotas de novo. |
| `clear bgp <endereço> soft in` | Reaplica a política de entrada sem derrubar a sessão. Exige `soft-reconfiguration inbound` (veja [BGP: ler a sessão quando algo está errado](/s/wiki/doc/bgp-ler-a-sessao-quando-algo-esta-errado-IexLNQLP73)). |

É operacional: não muda nada em disco. Exige conta de administrador, porque reiniciar sessão é uma queda de propósito.

# Manutenção sem derrubar tráfego

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

O **graceful shutdown** (RFC 8326) faz o tráfego **escoar** em vez de cair:

* os anúncios desta caixa saem marcados com a community de graceful shutdown;
* as rotas que esta caixa recebeu passam a ter preferência local zero.

Ou seja, ela deixa de ser o caminho preferido, e quem tiver outro caminho assume. Depois da manutenção, `no bgp graceful-shutdown` desfaz as duas coisas.

# Como saber se deu certo


:::info
Confira pelo efeito, não pelo texto:

* `show bgp <prefixo>` **no vizinho** deve mostrar a community `gracefulShutdown`;
* `show bgp <prefixo>` **aqui** deve mostrar preferência local 0.

Se a configuração tem a linha e o vizinho não vê a community, a sessão não reanunciou ainda.

:::

# Ver também

* [BGP: validação de origem (RPKI) e operar a sessão](/s/wiki/doc/bgp-validacao-de-origem-rpki-e-operar-a-sessao-ffzE1SG8ip) — a página que reúne este assunto
