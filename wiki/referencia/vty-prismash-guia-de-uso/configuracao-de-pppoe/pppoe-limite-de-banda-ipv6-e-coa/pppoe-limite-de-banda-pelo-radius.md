# PPPoE: limite de banda pelo RADIUS

Esta página diz como o seu RADIUS informa o plano de banda de cada assinante e como a caixa o aplica. É para quem cadastra os planos no RADIUS ou no sistema de gestão (IXC e outros).


:::info
**Em poucas palavras:** mande `Prisma-Rate-Limit-Down` e `Prisma-Rate-Limit-Up`, em kbit/s, no Access-Accept. A caixa também entende o `Cisco-AVPair`. O dicionário para instalar no RADIUS sai de `show aaa radius dictionary`.

:::

# Os atributos do Prisma

O limite de cada sessão vem do RADIUS, no Access-Accept, em dois atributos do próprio Prisma (fornecedor 67033, o número IANA do produto):

| Atributo | Número | Tipo | O que é |
|----------|--------|------|---------|
| `Prisma-Rate-Limit-Down` | 1      | inteiro | Download (da caixa para o assinante), em kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | inteiro | Upload (do assinante para a caixa), em kbit/s |

* `20000` é 20 Mbit/s.
* 0, ou o atributo ausente, é sem limite naquele sentido.
* O máximo é 10 Gbit/s.

# Instalar o dicionário no RADIUS

O **dicionário** é o arquivo que ensina ao servidor RADIUS o nome e o número dos atributos. Ele sai da própria caixa:

```
prisma> show aaa radius dictionary
```

* **No FreeRADIUS:** salve o que esse comando imprime como `/usr/share/freeradius/dictionary.prisma` e acrescente `$INCLUDE /usr/share/freeradius/dictionary.prisma` ao arquivo `/etc/freeradius/3.0/dictionary`.
* **No IXC ou em outro sistema:** cadastre o fornecedor 67033 e os dois atributos da tabela.

# O `Cisco-AVPair`

O `Cisco-AVPair` também é lido, quando o pacote não traz nenhum atributo do Prisma. Se trouxer os dois, vale o do Prisma.

| `Cisco-AVPair` | O que limita |
|--------------|--------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-máx> conform-action transmit exceed-action drop` | O download, em bits por segundo |
| `lcp:interface-config=rate-limit input <bps> ...` (o mesmo formato) | O upload: `input` é o que a caixa recebe do assinante |
| `lcp:interface-config#1=...` | O mesmo, na forma numerada |
| `ip:sub-qos-policy-out=<nome>` ou `subscriber:sub-qos-policy-out=<nome>` | O download do `rate-profile` com esse nome |
| `ip:sub-qos-policy-in=<nome>` ou `subscriber:sub-qos-policy-in=<nome>` | O upload do `rate-profile` com esse nome |

## Planos por nome: `rate-profile`

Uma política `sub-qos-policy` só traz um nome. A taxa que ele quer dizer é configurada na caixa, em `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

## O que invalida o `Cisco-AVPair`

* Um `Cisco-AVPair` de taxa fora desses formatos (um `rate-limit` com `access-group`, sem as ações, uma taxa com sufixo) faz **nenhuma** das taxas Cisco do pacote valer. A caixa registra o motivo: metade de um plano não é um plano.
* Um nome sem `rate-profile` deixa aquele sentido sem limite, também registrado.
* O `Mikrotik-Rate-Limit` não é lido.

# Como a caixa aplica o limite

* **Upload:** por um **policer** no dataplane, na interface da própria sessão. Um policer é um limitador que descarta o que passa do limite.
* **Download:** por padrão, por uma **fila** (o shaper, veja [PPPoE: fila ou descarte (shaper e policer)](/s/wiki/doc/pppoe-fila-ou-descarte-shaper-e-policer-z3ga1tydGN)). Com `rate-limit download policer`, também por um policer.
* **Sem limite do RADIUS:** a sessão recebe o `rate-limit default` do bloco `pppoe`, se houver.

## A rajada aceita

A **rajada** é quanto o policer deixa passar de uma vez acima da taxa (o "balde" dele). Ela é meio segundo da taxa, nunca menos de 15.000 bytes, venha a taxa dos atributos do Prisma ou do `Cisco-AVPair`. Os números de rajada do `Cisco-AVPair` são conferidos e não usados.

Por que meio segundo: é o que deixa **uma** conexão TCP, como a de um teste de velocidade, chegar ao plano.

* Com um décimo de segundo (0.155.1), ela chegava à metade (25 Mbit/s num plano de 50), embora o UDP passasse exato.
* Até a 0.155.0, o balde era oito vezes maior, e um teste curto media de 7% a 90% acima do plano.

# Ver também

* [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) — a página que reúne este assunto
* [PPPoE: Disconnect e CoA](/s/wiki/doc/pppoe-disconnect-e-coa-KTUMht70Rr) — trocar o plano com a sessão de pé
