# BGP: validação de origem (RPKI) e operar a sessão

Esta página reúne duas tarefas do dia a dia de uma borda BGP: validar a origem das rotas com RPKI e diagnosticar uma sessão que não está fazendo o que devia. Ela faz parte de [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).


:::info
**Em poucas palavras:** ligue a caixa ao seu validador RPKI e negue só o que vier `invalid`. Para operar, comece por `show bgp summary`: ele diz também se os prefixos do BGP chegaram ao encaminhamento.

:::

# Os termos desta página

* **RPKI** é o sistema que diz qual AS pode anunciar qual prefixo. Um **ROA** é um desses registros.
* **Validador** (ou **cache**) é o servidor que baixa os ROAs e entrega a lista pronta ao roteador, pelo protocolo **RTR**.
* `valid`, `invalid` e `notfound` são as três marcas que uma rota recebe: confere, contradiz, ou nenhum ROA cobre.

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [BGP: validação de origem (RPKI)](/s/wiki/doc/bgp-validacao-de-origem-rpki-efxFo67xJV) | Ligar o validador, a política recomendada e os avisos do `commit` |
| [BGP: quando o validador RPKI cai](/s/wiki/doc/bgp-quando-o-validador-rpki-cai-yg8ZjWVwdd) | O que muda com o cache fora e como a caixa avisa |
| [BGP: ler a sessão quando algo está errado](/s/wiki/doc/bgp-ler-a-sessao-quando-algo-esta-errado-IexLNQLP73) | `show bgp summary`, `received-routes` e as respostas quando o roteamento não responde |
| [BGP: clear e manutenção sem derrubar tráfego](/s/wiki/doc/bgp-clear-e-manutencao-sem-derrubar-trafego-MCPCMFSZf6) | Reiniciar uma sessão e escoar o tráfego com graceful shutdown |

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a página que reúne este assunto
