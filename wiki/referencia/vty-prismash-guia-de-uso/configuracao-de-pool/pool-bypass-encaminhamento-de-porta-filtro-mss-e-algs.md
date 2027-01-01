# Pool: bypass, encaminhamento de porta, filtro, MSS e ALGs

Esta página reúne os ajustes que mudam como o tráfego passa pelo pool: o que não é traduzido, as portas abertas para dentro, quem pode alcançar um assinante, o tamanho dos segmentos TCP e os protocolos que precisam de ajuda (ALGs). Todos são aplicados **no lugar**: mudar não derruba ninguém.

# Exemplo

```
prisma# [edit nat / cgnat / pool residencial] bypass destination 198.51.100.0/24
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] alg ftp on
```


1. O tráfego para `198.51.100.0/24` sai sem tradução.
2. O MSS dos handshakes TCP é ajustado sozinho a partir das MTUs.
3. O ALG de FTP fica ligado (ele já vem ligado; a linha só deixa isso escrito).

# Bypass — o que não é traduzido

| Comando | Argumento | Efeito |
|---------|-----------|--------|
| `bypass source <prefixo>` | `<A.B.C.D/M>` | origem que precisa manter o próprio endereço |
| `bypass destination <prefixo>` | `<A.B.C.D/M>` | destino que precisa enxergar a origem real |

Tráfego em bypass sai **sem tradução e sem alocar nada**.

# Encaminhamento de porta

```
forward tcp <porta-pública> to <ip-privado> <porta-privada>
forward udp <porta-pública> to <ip-privado> <porta-privada>
```

Fixa uma porta de entrada num assinante: quem está na internet alcança aquele host pela porta pública. **O endereço público é o do próprio assinante** — não um IP avulso do pool.

# Comportamento NAT: quem alcança um mapeamento aberto

| Comando | Efeito |
|---------|--------|
| `filter endpoint-independent` | qualquer um alcança um mapeamento aberto (*full cone*) — **padrão** |
| `filter address-dependent` | só o remoto que o assinante contatou (*restricted cone*) |

Corresponde ao REQ-8 da RFC 4787.

# MSS clamping

O **MSS** é o tamanho máximo de dados num segmento TCP. **MSS clamping** é a caixa rebaixar esse valor no início da conexão para que os segmentos caibam no caminho.

```
tcp-mss <536-9000>
tcp-mss auto
```

| Comando | Efeito |
|---------|--------|
| `tcp-mss <536-9000>` | rebaixa o MSS dos handshakes para esse valor |
| `tcp-mss auto` | deriva o valor das MTUs das interfaces com `cgnat inside` ou `cgnat outside`: a menor delas menos 40 (com as interfaces no padrão da caixa, 1500, dá 1460) |
| `no tcp-mss` | desliga |

* Com `auto`, enquanto nenhuma interface estiver no CGNAT, ele não tem de onde derivar e não rebaixa nada.
* Abaixo de 536 (o MSS que todo host IPv4 aceita) o valor não serve para nada, e acima de 9000 não descreve caminho nenhum: os dois são recusados.

O modo de falha que isso corrige: sem clamp, o par descarta o segmento e a conexão trava — em silêncio, com um contador afirmando que tudo foi aplicado.

# ALGs

Um **ALG** (*Application Layer Gateway*) ajuda protocolos que carregam um endereço dentro do conteúdo do pacote — ou, no caso do `esp`, que não têm porta nenhuma para o CGNAT usar. Sem o ALG, eles anunciam o endereço privado para o outro lado e a conexão de dados nunca se estabelece.

```
alg ftp  <on|off>
alg rtsp <on|off>
alg pptp <on|off>
alg esp  <on|off>
alg sip  <on|off>
```

| ALG | O que reescreve |
|-----|-----------------|
| `ftp` | PORT/EPRT e as respostas 227/229 |
| `rtsp` | o `client_port` do cabeçalho Transport |
| `pptp` | o canal de controle e o canal de dados GRE |
| `esp` | nada do payload: amarra o túnel IPsec ao gateway remoto |
| `sip` | `Via`, `Contact` e o SDP do SIP sobre UDP, e abre o par RTP/RTCP |

Os cinco vêm **ligados**. `alg <nome> off` é a exceção escrita no pool. `no alg <nome>` devolve o ALG ao padrão do equipamento, em vez de fixá-lo num valor.

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a visão geral
* [Pool NAT64: assinantes só IPv6](/s/wiki/doc/pool-nat64-assinantes-so-ipv6-17ba8jFwFF) — o que muda num pool NAT64
