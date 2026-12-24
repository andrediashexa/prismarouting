# PPPoE: limite de banda, IPv6 e CoA

O limite de banda por assinante, o IPv6 e o Disconnect e CoA. Esta página faz parte de [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).

## Limite de banda por assinante

O limite de cada sessão vem do RADIUS, no Access-Accept, em dois atributos do próprio Prisma (fornecedor 67033, o número IANA do produto):

| Atributo | Número | Tipo | O que é |
|----------|--------|------|---------|
| `Prisma-Rate-Limit-Down` | 1      | inteiro | download (da caixa para o assinante), em kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | inteiro | upload (do assinante para a caixa), em kbit/s |

0, ou o atributo ausente, é sem limite naquele sentido. `20000` é 20 Mbit/s. O máximo é 10 Gbit/s.

O `Cisco-AVPair` também é lido, quando o pacote não traz nenhum atributo do Prisma (se trouxer os dois, vale o do Prisma):

| `Cisco-AVPair` | O que limita |
|--------------|--------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-máx> conform-action transmit exceed-action drop` | o download, em bits por segundo |
| `lcp:interface-config=rate-limit input <bps> ...` (o mesmo formato) | o upload: `input` é o que a caixa recebe do assinante |
| `lcp:interface-config#1=...` | o mesmo, na forma numerada |
| `ip:sub-qos-policy-out=<nome>` ou `subscriber:sub-qos-policy-out=<nome>` | o download do `rate-profile` com esse nome |
| `ip:sub-qos-policy-in=<nome>` ou `subscriber:sub-qos-policy-in=<nome>` | o upload do `rate-profile` com esse nome |

Uma política só traz um nome; a taxa que ele quer dizer é configurada na caixa, em `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

Um `Cisco-AVPair` de taxa fora desses formatos (um `rate-limit` com `access-group`, sem as ações, uma taxa com sufixo) faz **nenhuma** das taxas Cisco do pacote valer, e a caixa registra o motivo: metade de um plano não é um plano. Um nome sem `rate-profile` deixa aquele sentido sem limite, também registrado. O `Mikrotik-Rate-Limit` não é lido.

O dicionário para instalar no seu servidor RADIUS sai da própria caixa:

```
prisma> show aaa radius dictionary
```

No FreeRADIUS, salve o que esse comando imprime como `/usr/share/freeradius/dictionary.prisma` e acrescente `$INCLUDE /usr/share/freeradius/dictionary.prisma` ao arquivo `/etc/freeradius/3.0/dictionary`. No IXC ou em outro sistema, cadastre o fornecedor 67033 e os dois atributos da tabela.

O upload é aplicado por um policer no dataplane, na interface da própria sessão: o que passa do limite é descartado. O download, por padrão, por uma fila (a seção seguinte); com `rate-limit download policer`, também por um policer. A rajada aceita (o balde do policer) é meio segundo da taxa, nunca menos de 15.000 bytes, venha a taxa dos atributos do Prisma ou do `Cisco-AVPair`: os números de rajada do `Cisco-AVPair` são conferidos e não usados. Meio segundo é o que deixa **uma** conexão TCP, como a de um teste de velocidade, chegar ao plano: com um décimo de segundo (0.155.1) ela chegava à metade (25 Mbit/s num plano de 50), embora o UDP passasse exato. Até a 0.155.0 o balde era oito vezes maior, e um teste curto media de 7% a 90% acima do plano. Uma sessão sem limite do RADIUS recebe o `rate-limit default` do bloco `pppoe`, se houver.

### Fila ou descarte: shaper e policer

Por padrão, o **download** de cada sessão passa por uma fila própria no dataplane (o shaper): o que chega acima do plano espera na fila e sai no ritmo do plano, em vez de ser descartado. A fila guarda até 100 ms do plano (25.000 bytes num plano de 2 Mbit/s, 250.000 num de 20 Mbit/s). Para que um download TCP não a mantenha cheia, a caixa descarta um pacote de vez em quando enquanto a espera passa de 15 ms (CoDel). O **upload** continua por policer: o que passa do plano é descartado.

Medido num plano de 20 Mbit/s, o shaper contra o policer:

|     | shaper | policer |
|-----|--------|---------|
| uma conexão TCP | 19,3 Mbit/s, 17 retransmissões | 19,7 Mbit/s, 823 retransmissões |
| ping durante essa conexão | 25 ms  | 12 ms   |
| quatro conexões dividindo o plano | por igual (Jain 0,994) | desigual (Jain 0,832) |
| UDP a 40 Mbit/s | chega o plano, 19,6 | chega o plano, 20,3 |
| ping durante esse UDP | até 104 ms: a fila cheia | 12 ms   |

O shaper mede o plano em bytes IP, sem os cabeçalhos PPPoE e Ethernet, por isso um teste de velocidade TCP lê um pouco abaixo de 20 (o máximo é 19,47). Um assinante que manda UDP acima do plano sem parar espera, no próprio tráfego, até o tamanho da fila; o dos outros assinantes não é afetado.

Para voltar ao policer no download:

```
prisma# [edit pppoe] rate-limit download policer
```

`no rate-limit download` volta ao padrão. A troca, em qualquer sentido, reinicia o plano de controle do PPPoE: todas as sessões caem e discam de novo, já com a nova escolha. O `show pppoe summary` diz o que aplica cada sentido.

Um NMS acompanha as filas pelo SNMP, em `prBngShaper`: o que aplica cada sentido, as filas agora e os pacotes que passaram, esperaram e foram descartados, somados na caixa inteira (veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb)).

Ao atualizar uma caixa que já tem PPPoE, os arquivos do plano de controle são reescritos na próxima carga da configuração. Nessa hora as sessões discam de novo, uma vez, e o download passa para o shaper.

## IPv6

Sem nenhuma declaração `ipv6`, a sessão continua só IPv4, como antes: o CPE que pede IPv6 recebe recusa. Com elas, cada sessão negocia o IPv6CP e recebe dois prefixos:

* **o da WAN**, um /64, anunciado por Router Advertisement: o CPE monta o próprio endereço nele (SLAAC). Vem do `Framed-IPv6-Prefix` do RADIUS quando ele manda um, e do `ipv6 prefix-pool` quando não;
* **o delegado**, para a LAN do cliente, entregue por DHCPv6 quando o CPE pede (prefix delegation). Vem do `Delegated-IPv6-Prefix` do RADIUS quando ele manda um, e do `ipv6 delegated-pool` quando não.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```

A caixa é `fe80::1` em toda sessão; o roteador padrão do CPE é ela. Os dois prefixos são roteados no dataplane para a sessão: o tráfego IPv6 do assinante é roteado, não traduzido pelo CGNAT. O limite de banda da sessão vale para o IPv6 também, no mesmo balde do IPv4: um plano de 20 Mbit/s é 20 Mbit/s somando os dois.

O RADIUS recebe na contabilização o `Framed-IPv6-Prefix` e o `Framed-Interface-Id` já no Accounting-Start, e o `Delegated-IPv6-Prefix` numa atualização intermediária enviada na hora em que o prefixo é delegado.

## Disconnect e CoA

Com `dynamic-authorization`, o seu RADIUS (ou o IXC) pode, sem o assinante discar de novo:

* **derrubar uma sessão** com um Disconnect-Request, identificando-a por `User-Name` ou por `Acct-Session-Id`. A caixa responde Disconnect-ACK, a sessão cai e o Stop sai com `Acct-Terminate-Cause = Admin-Reset`;
* **trocar o limite de banda** com um CoA-Request com `Prisma-Rate-Limit-Down` e/ou `-Up`, ou com um `Cisco-AVPair` de taxa: vale na hora, na sessão de pé. Um sentido ausente fica como estava; 0 tira o limite naquele sentido;
* **dar um prazo à sessão** com `Session-Timeout` num CoA-Request: ela cai quando ele vence.

Um CoA-Request com um atributo que a caixa não aplica (um `Mikrotik-Rate-Limit`, um `Filter-Id`), uma taxa acima de 10 Gbit/s, um `Cisco-AVPair` de taxa mal formado ou um `sub-qos-policy` sem `rate-profile` é recusado inteiro com CoA-NAK, e nada muda. Um pedido de um endereço que não é `client`, ou com o segredo errado, não recebe resposta nenhuma.

O endereço de cada sessão vem do RADIUS (`Framed-IP-Address`) quando ele manda um, e do `address-pool` quando não. Para o CGNAT traduzir as sessões, os endereços que elas recebem têm de estar no `prefix-inside` de um pool (um pool sem `vrf`, ou com `vrf 0`), como os de qualquer assinante; uma sessão cujo endereço nenhum pool cobre conecta e tem tudo o que envia descartado. O `commit` confere cada `address-pool` contra os pools; os `Framed-IP-Address` ele não enxerga. Endereços públicos que devem sair sem tradução vão num `deny` do `prefix-list-inside` do pool.

O `commit check` recusa também tudo o que está na tabela abaixo, antes de aplicar qualquer coisa.

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a página que reúne este assunto
