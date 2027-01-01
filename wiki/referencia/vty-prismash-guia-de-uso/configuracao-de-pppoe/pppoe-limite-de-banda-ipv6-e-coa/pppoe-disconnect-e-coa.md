# PPPoE: Disconnect e CoA

Esta página mostra o que o seu RADIUS (ou o IXC) pode mudar numa sessão de pé, sem o assinante discar de novo: derrubá-la, trocar o plano ou dar um prazo a ela.


:::info
**Em poucas palavras:** ligue `dynamic-authorization listen` e cadastre cada servidor em `dynamic-authorization client`. Um pedido com algo que a caixa não aplica é recusado inteiro com CoA-NAK; um pedido de quem não é `client` não recebe resposta.

:::

# Ligar

```
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
```

A caixa passa a escutar em `10.0.0.1`, porta 3799, e só aceita pedidos de `192.0.2.10` com aquele segredo. Ligar o `dynamic-authorization` reinicia o plano de controle PPPoE (todas as sessões caem uma vez). As declarações completas estão em [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki/doc/pppoe-servidores-radius-aaa-radius-dxJW14La8r).

# O que o RADIUS pode pedir

| Pedido | Como | O que acontece |
|--------|------|----------------|
| **Derrubar uma sessão** | Disconnect-Request, identificando-a por `User-Name` ou por `Acct-Session-Id` | A caixa responde Disconnect-ACK, a sessão cai e o Stop sai com `Acct-Terminate-Cause = Admin-Reset`. |
| **Trocar o limite de banda** | CoA-Request com `Prisma-Rate-Limit-Down` e/ou `-Up`, ou com um `Cisco-AVPair` de taxa | Vale na hora, na sessão de pé. Um sentido ausente fica como estava; 0 tira o limite naquele sentido. |
| **Dar um prazo à sessão** | `Session-Timeout` num CoA-Request | A sessão cai quando ele vence. |

# O que é recusado

Um CoA-Request é recusado **inteiro** com CoA-NAK, e nada muda, quando traz:

* um atributo que a caixa não aplica (um `Mikrotik-Rate-Limit`, um `Filter-Id`);
* uma taxa acima de 10 Gbit/s;
* um `Cisco-AVPair` de taxa mal formado;
* um `sub-qos-policy` sem `rate-profile`.

Um pedido de um endereço que não é `client`, ou com o segredo errado, **não recebe resposta nenhuma**.

# Como saber se deu certo

* Depois de um CoA de banda, `show pppoe sessions` mostra o novo limite na coluna download/upload da sessão.
* Depois de um Disconnect, a sessão some de `show pppoe sessions` e o RADIUS recebe o Accounting-Stop com `Admin-Reset`.

# Ver também

* [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) — a página que reúne este assunto
* [PPPoE: o que o commit recusa](/s/wiki/doc/pppoe-o-que-o-commit-recusa-bai7HUtjjz) — as recusas do `dynamic-authorization`
