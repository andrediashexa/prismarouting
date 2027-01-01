# PPPoE: sessões, histórico e registro

Esta página mostra como ver e derrubar as sessões PPPoE que estão de pé. É o que você usa no dia a dia do NOC: conferir se um assinante está conectado, com que endereço e plano, e encerrar uma sessão. Ela faz parte de [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).


:::info
**Em poucas palavras:** `show pppoe sessions` lista quem está conectado; `show pppoe session <id>` detalha uma sessão; `clear pppoe session ...` derruba. O histórico de quem tinha cada endereço e o registro do plano de controle estão nas páginas-filhas.

:::

# Um exemplo

```
prisma> show pppoe summary
```

O resumo diz se o plano de controle PPPoE está rodando, quantas sessões estão ativas, começando e terminando, e cada servidor RADIUS. A partir dele, `show pppoe sessions` lista as sessões, e o id da primeira coluna serve para `show pppoe session <id>` ou `clear pppoe session <id>`.

# Ver as sessões

| Comando | O que mostra |
|---------|--------------|
| `show pppoe sessions` | Uma linha por sessão: o id, o usuário, o endereço, o limite (download/upload, `-` sem limite) e há quanto tempo está de pé. Uma sessão ainda autenticando diz `start` no lugar do tempo. Uma sessão com IPv6 tem embaixo uma linha `ipv6` com o prefixo da WAN e uma `delegated` com o prefixo delegado. |
| `show pppoe session <id>` | Uma sessão inteira: os prefixos IPv6, o MAC do CPE, o tráfego e o limite. Veja abaixo o que ela mostra de cada sentido. |
| `show pppoe summary` | Se o plano de controle PPPoE está rodando, quantas sessões estão ativas, começando e terminando, cada servidor RADIUS (com `failed` se o plano de controle o deu como fora) e o resumo da configuração. |

O que `show pppoe session <id>` mostra de cada sentido limitado:

* **por policer** (descarte): quantos pacotes ele deixou passar e quantos descartou;
* **por shaper** (fila): o que está na fila agora, quantos pacotes passaram direto e quantos esperaram, quanto esperaram (média e máximo) e o que foi descartado: fila cheia, CoDel, ou buffers da caixa.

# Derrubar sessões

| Comando | O que faz |
|---------|-----------|
| `clear pppoe session <id>` | Encerra uma sessão. O id é o da primeira coluna de `show pppoe sessions`, o mesmo `Acct-Session-Id` que o RADIUS recebeu. |
| `clear pppoe session user <nome>` | Encerra as sessões de um usuário. |
| `clear pppoe session address <A.B.C.D>` | Encerra a sessão que tem aquele endereço interno, achada em `show pppoe sessions`. |
| `clear pppoe session all` | Encerra todas. |

Uma sessão encerrada manda PADT ao CPE (o aviso de fim de sessão do PPPoE) e Accounting-Stop ao RADIUS. O CPE disca de novo.

As interfaces que o dataplane cria para as sessões nunca entram na configuração: são assinantes discando, não algo que alguém configurou.

# Pela API de gerência

Tudo isso também está na API de gerência (gRPC), com campos tipados:

* as sessões, uma sessão com seus policers, o resumo com os contadores do histórico e das recusas;
* o histórico e a verificação da cadeia;
* o `clear` por id, usuário, endereço ou todas.

Os blocos `pppoe` e `aaa` são lidos e escritos como campos pelo `GetConfig` e pelo `SetConfig`. Os segredos nunca voltam numa leitura.

# O resto deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [PPPoE: quem tinha este endereço (histórico de sessões)](/s/wiki/doc/pppoe-quem-tinha-este-endereco-historico-de-sessoes-oY5gulmPuw) | Qual assinante usava um endereço num instante passado, e como provar que o histórico não foi editado |
| [PPPoE: onde a caixa aceita PPPoE](/s/wiki/doc/pppoe-onde-a-caixa-aceita-pppoe-PkdovWH0cm) | Por que a caixa ignora PPPoE fora das portas de acesso e o que faz com um MAC repetido |
| [PPPoE: o registro do plano de controle](/s/wiki/doc/pppoe-o-registro-do-plano-de-controle-xAMGenb2il) | As partidas, paradas e quedas de RADIUS no `show log` |

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a página que reúne este assunto
