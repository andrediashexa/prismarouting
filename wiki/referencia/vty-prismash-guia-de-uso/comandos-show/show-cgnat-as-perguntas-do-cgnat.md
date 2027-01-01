# show cgnat: as perguntas do CGNAT

Esta página lista os comandos `show cgnat` e mostra como ler os que mais aparecem numa investigação. Use quando um assinante reclama, quando pacotes somem ou quando um ALG ou um encaminhamento de porta não funciona.


:::info
**Em poucas palavras:** os quatro primeiros (`subscriber`, `translation`, `top`, `drops`) respondem a pergunta de um operador em vez de reportar um contador. Todos tiram a resposta do **dataplane** (a parte da caixa que encaminha e traduz os pacotes), e todos são respondidos aqui, sem descer até a linha de comando do dataplane.

:::

# Exemplo: o que o dataplane tem de ALG

Um **ALG** é um ajudante que lê dentro de protocolos como FTP e SIP e corrige os endereços e portas que eles carregam, para passarem pelo NAT.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

* A primeira linha é o pool (`provider-a`).
* Embaixo vêm os **cinco** ALGs do produto, um por linha: o nome, `on` ou `off`, e a descrição que a caixa imprime em inglês.
* É a tela para "as transferências FTP deste cliente travam": ela diz se o ALG está ligado **no dataplane**, que não é a mesma pergunta que se ele está no arquivo.

# Os comandos

## Perguntas sobre assinantes

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat subscriber` | `<endereço-interno>` | Tudo sobre um assinante |
| `show cgnat translation` | `<endereço-público> <porta> [at <tempo>]` | Quem estava atrás de um endereço público e porta; com `at`, num instante passado. Ver [show cgnat translation](/s/wiki/doc/show-cgnat-translation-de-quem-era-o-ip-e-a-porta-3HQsilbbQe) |
| `show cgnat top` | `[<n>]`   | Os assinantes mais próximos de esgotar seus blocos |
| `show cgnat drops` |           | Por que pacotes não passaram |

## Capacidade e estado

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat pool` | `[<pool>]` | Os pools configurados, a capacidade de cada um e a distribuição de quanto os assinantes usam do próprio bloco. Com o nome, um pool só, mais o que ele traduz e para onde, e de qual prefix-list cada lado veio |
| `show cgnat session` |           | As sessões ativas por thread |
| `show cgnat memory` |           | A memória do CGNAT: quanto o heap tem, quanto está em uso, quantas sessões ainda cabem e o valor dado |
| `show cgnat blocks` |           | Os blocos alocados em `mode bpa`, e quantos um encaminhamento de porta prende |
| `show cgnat identity` |           | Quantas identidades de assinante a caixa tem e quando as leu; nunca uma identidade em si |

## Registro e auditoria

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat logging` |           | O estado da exportação dos eventos de bloco: UDP, TCP e syslog |
| `show cgnat history` |           | A trilha datada de configuração |
| `show cgnat history verify` |           | Confere o encadeamento de hashes da trilha e nomeia a primeira entrada que não bate |

## O que o dataplane está fazendo

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat alg` |           | Quais ALGs o dataplane tem ligados, por pool |
| `show cgnat forward` | `[<pool>]` | Os encaminhamentos de porta que o dataplane tem |
| `show cgnat ha` | `[peer <arquivo>]` | Se esta caixa e o par mapeiam os assinantes do mesmo jeito. Sem `peer`, compara com a cópia da configuração do par guardada na caixa |

## Só NAT64

`show cgnat` responde pelo dataplane inteiro, NAT44 e NAT64 juntos. Para as perguntas só do NAT64 há:

* `show nat64 pool`;
* `show nat64 subscriber <endereço-IPv6>`;
* `show nat64 translation <endereço-público> <porta>`.

Cada um recusa o que não é NAT64 e diz qual `show cgnat` responde.

# `show cgnat alg` e `show cgnat forward`: o que o dataplane tem, não o que o arquivo diz

As duas respondem uma pergunta diferente da que o `show configuration` responde. O arquivo diz o que foi pedido; estas dizem o que a caixa está fazendo. As duas coisas podem se separar sem aviso.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

Como ler: no pool `provider-a`, conexões TCP para o público `200.150.0.17:8080` vão para o assinante `100.64.0.5`, porta 80.

É a primeira coisa a estabelecer quando alguém liga dizendo que o encaminhamento de porta não funciona: se a caixa tem o encaminhamento. Aceita o nome de um pool para filtrar: `show cgnat forward provider-a`.

# O que cada resposta traz

| Comando | Na resposta você encontra |
|---------|---------------------------|
| `show cgnat subscriber <ip>` | O endereço público, a faixa de portas e `sessions N` |
| `show cgnat subscriber` de um IP fora dos pools | `not inside any configured pool`: é resposta, não erro |
| `show cgnat translation` | O assinante, mais `FORMULA`/`past or present`, ou `BPA` (ou `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | Os assinantes mais carregados, com as portas que seguram (ex.: `3/512`) |
| `show cgnat drops` | A seção *packets that did not get through*, com o motivo, por exemplo `no pool for source address` |


:::info
`show cgnat drops` **não mistura sucesso com falha.** Pacotes traduzidos aparecem sob o próprio cabeçalho, fora da seção de descartes. O VPP (o motor do dataplane) conta as duas coisas como se fossem iguais; durante um incidente, elas não são.

:::

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
* [show cgnat translation: de quem era o IP e a porta](/s/wiki/doc/show-cgnat-translation-de-quem-era-o-ip-e-a-porta-3HQsilbbQe) — a pergunta de uma ordem judicial
