# PPPoE 5: aplicar e ver a primeira sessão

Quinto passo do roteiro PPPoE: aplicar a configuração, gravar em disco e conferir que o primeiro assinante conectou.

# 8. Aplique e grave

Confira o que vai entrar, aplique e grave:

```
prisma# [edit] show configuration compare
prisma# [edit] commit comment "BNG: PPPoE na VLAN 100"
prisma# [edit] exit
prisma> save
```

No `compare`, tudo com `+` é o que entra, com os segredos em branco.

O `commit` confere o bloco antes de aplicar. Ele recusa, dizendo por quê, o que não daria certo:

* sem `interface` ou sem `gateway`;
* ninguém para autenticar, ninguém para dar endereço;
* interfaces de acesso em duas placas;
* uma sub-interface sem `vlan`;
* uma interface que o dataplane não tem;
* um `address-pool` fora de todo pool do CGNAT;
* um `dynamic-authorization listen` num endereço que a caixa não tem.

O `commit check` diz exatamente o mesmo antes de aplicar qualquer coisa. Dá para rodá-lo primeiro, antes da janela de manutenção. Aceito, o `commit` imprime uma linha `pppoe:` dizendo o que o plano de controle PPPoE fez. Uma mudança que só releu o RADIUS termina em `no session dropped`.


:::warning
`commit` faz valer agora; `save` grava em disco. Sem o `save`, tudo some no próximo boot.

:::

# 9. Confira a primeira sessão

Ligue um CPE na VLAN 100 com um usuário que o seu RADIUS conhece e confira, nesta ordem.

## O plano de controle e a configuração

```
prisma> show pppoe summary
```

| Linha | O que deve dizer |
|-------|------------------|
| `control plane` | `running`. `configured, NOT running` é um plano de controle que não subiu: veja `show log kind exit` |
| `sessions` | Quantas sessões estão ativas, começando e terminando |
| `session trail` | Quantas linhas o histórico de sessões já gravou. `NOT written` é sessão pela qual a caixa não consegue responder |
| `access interfaces` | `enp1s0.100`     |
| `radius` e uma linha por servidor | O modo, os tempos e cada servidor com seu papel. `failed` ao lado de um servidor que não está respondendo |
| `rate limit` | De onde vem o plano e o padrão, e embaixo o que aplica cada sentido (shaper ou policer) |

## As sessões

```
prisma> show pppoe sessions
```

Uma linha por sessão: o id (o mesmo `Acct-Session-Id` que o RADIUS recebeu), o usuário, o endereço que recebeu, o plano em download/upload (`-` sem limite) e há quanto tempo está de pé. Uma sessão ainda autenticando mostra `start` no lugar do tempo. Com IPv6, embaixo vêm as linhas `ipv6` (a WAN) e `delegated` (o prefixo da LAN).

## Uma sessão inteira

Use o id da primeira coluna:

```
prisma> show pppoe session <id>
```

Mostra o MAC do CPE, os prefixos IPv6, o tráfego e, para cada sentido limitado, quanto passou, quanto esperou na fila e quanto foi descartado. É a tela para quando o assinante diz que o plano não chega.

## O tráfego dele no CGNAT

Use o endereço que a sessão recebeu:

```
prisma> show cgnat subscriber 100.64.0.10
```

Depois que o assinante navega, aparecem o bloco de portas e as sessões dele, como para qualquer assinante do pool.

## No seu RADIUS

Cada sessão deixa um Accounting-Start, as atualizações intermediárias a cada 300 s (`interim-interval`) com os bytes dela e, ao cair, um Accounting-Stop.

## Derrubar uma sessão de teste

Use `clear pppoe session <id>` (ou `user <nome>`, `address <A.B.C.D>`, `all`). O CPE recebe PADT (o aviso de fim de sessão), o RADIUS recebe o Stop, e o CPE disca de novo.

# Próximo passo

[PPPoE 6: quem tinha o endereço](/s/wiki/doc/pppoe-6-quem-tinha-o-endereco-ptkeWxdrQf)
