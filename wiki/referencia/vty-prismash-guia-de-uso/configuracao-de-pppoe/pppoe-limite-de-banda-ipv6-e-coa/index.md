# PPPoE: limite de banda, IPv6 e CoA

Esta página reúne o que o RADIUS decide sobre cada sessão PPPoE: o plano de banda, o IPv6 e as mudanças com a sessão de pé (Disconnect e CoA). Ela faz parte de [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).


:::info
**Em poucas palavras:** o RADIUS manda, no Access-Accept, o limite de banda e, se houver, os prefixos IPv6 da sessão. Depois, com `dynamic-authorization`, ele pode trocar o limite ou derrubar a sessão sem o assinante discar de novo.

:::

# Um exemplo de plano

Um Access-Accept com `Prisma-Rate-Limit-Down = 20000` e `Prisma-Rate-Limit-Up = 10000` dá à sessão 20 Mbit/s de download e 10 Mbit/s de upload. Na caixa:

* o **upload** passa por um policer: o que passa de 10 Mbit/s é descartado;
* o **download** passa por uma fila (o shaper): o que chega acima de 20 Mbit/s espera e sai no ritmo do plano;
* o IPv6 da sessão, se ligado, divide o mesmo limite com o IPv4.

Uma sessão para a qual o RADIUS não mandou limite recebe o `rate-limit default` do bloco `pppoe`, se houver.

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [PPPoE: limite de banda pelo RADIUS](/s/wiki/doc/pppoe-limite-de-banda-pelo-radius-Npq9aUds0B) | Os atributos que o RADIUS manda, o `Cisco-AVPair`, o dicionário e a rajada aceita |
| [PPPoE: fila ou descarte (shaper e policer)](/s/wiki/doc/pppoe-fila-ou-descarte-shaper-e-policer-z3ga1tydGN) | Como o download é enfileirado, o que foi medido e como voltar ao policer |
| [PPPoE: IPv6 nas sessões](/s/wiki/doc/pppoe-ipv6-nas-sessoes-xKyjucrKZw) | Os dois prefixos de cada sessão e de onde eles vêm |
| [PPPoE: Disconnect e CoA](/s/wiki/doc/pppoe-disconnect-e-coa-KTUMht70Rr) | Derrubar uma sessão, trocar o plano ou dar um prazo, a partir do RADIUS |

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a página que reúne este assunto
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki/doc/pppoe-servidores-radius-aaa-radius-dxJW14La8r) — o `rate-profile` e o `dynamic-authorization`
