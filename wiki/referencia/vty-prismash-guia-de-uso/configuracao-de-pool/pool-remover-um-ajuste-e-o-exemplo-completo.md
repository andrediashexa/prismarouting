# Pool: remover um ajuste e o exemplo completo

Como remover um ajuste de um pool com `no`, e um exemplo completo. Esta página faz parte de [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

# Removendo um ajuste: `no`

Dentro do bloco, `no <ajuste>` tira o ajuste. `no ?` lista o que pode ser tirado, e `?` depois da palavra continua oferecendo o argumento:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

Tirar um timeout, um ALG ou um limite **não é o mesmo que ajustá-lo para o valor padrão**: o pool volta a **herdar** o global, e a linha desaparece da configuração em vez de aparecer nela com um número dentro. Um `timeout udp 300` global mudado depois passa a valer para o pool de novo.

## Pool NAT64: assinantes só IPv6 saindo pelo IPv4 público

Um pool com `prefix-inside` IPv6 é um pool NAT64 (RFC 6146): o assinante que só tem IPv6 alcança servidores IPv4 pelo mesmo pool público, repartido em blocos de portas como no CGNAT IPv4. O assinante é o **prefixo delegado**, não um endereço: um /128 dentro de um /64 muda com as extensões de privacidade, e o prefixo é o que o RADIUS atribui a uma pessoa.

```
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/40
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 2048
   exit
```

Cada /56 de `2001:db8:1200::/40` recebe um bloco de 2048 portas pela mesma fórmula do modo determinístico. O assinante fala com `64:ff9b:1:c000:2:200::` e o servidor `192.0.2.2` vê o endereço público e uma porta do bloco desse assinante. Com o prefixo bem conhecido `64:ff9b::/96` (o padrão), endereços IPv4 não globais — privados, de documentação, de laboratório — não são alcançáveis, como manda a RFC 6052.

`subscriber-length` e `nat64-prefix` são campos de **mapeamento**: mudar qualquer um reconstrói o pool.

**Atenção:** o pool NAT64 fica em `nat` > `nat64`, não em `cgnat`. Escrito dentro de `cgnat`, como nas versões 0.150.0 a 0.150.11, ele é recusado no `commit check` e ao carregar o arquivo salvo, com a forma nova na mensagem — reescreva o pool em `nat64` antes de atualizar a caixa. Em `nat64` só existem pools; interfaces, logging, timeouts e memória continuam em `cgnat`, valendo para os dois tipos de pool. Um nome de pool é um pool só, nos dois níveis. Para ver só o NAT64 há `show nat64 pool`, `show nat64 subscriber <IPv6>`, `show nat64 translation <público> <porta>` e `clear nat64 subscriber <IPv6>`; o `show cgnat` continua mostrando a caixa inteira, NAT44 e NAT64.

**Determinístico ou BPA.** Em `mode bpa`, com `max-blocks`, `initial-allocation` e `block-stride`, o pool NAT64 aloca blocos sob demanda como um pool IPv4, e cada alocação e liberação sai no log nomeando o assinante pelo prefixo delegado (veja [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq)). Os outros ajustes do pool valem num pool NAT64 como num pool IPv4 — `reserve`, `tcp-mss`, `vrf` e `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts e `filter` —, com duas diferenças. O `tcp-mss auto` fica 20 bytes abaixo do de um pool IPv4, porque o cabeçalho IPv6 do lado do assinante é 20 bytes maior. E o `vrf` de um pool NAT64 é uma tabela IPv6: dois clientes podem ter o mesmo prefixo interno em VRFs diferentes, cada um com o seu pool.

**Encaminhamento de porta para um host IPv6.** Num pool NAT64 o `forward` aponta para um host do prefixo do assinante, e quem está na internet IPv4 alcança esse host pela porta pública:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

A porta pública tem de estar no bloco do próprio assinante, como num pool IPv4. Um segundo host do mesmo prefixo com a mesma porta privada é recusado.

**ALG num pool NAT64:** só o `ftp`, que traduz o `EPSV` e o `EPRT` de um cliente IPv6 para o `PASV` e o `PORT` de um servidor IPv4 (RFC 6384), e que num pool NAT64 vem **desligado** até você escrever `alg ftp on` (veja [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)).

**Recusados num pool NAT64:** `bypass`, para sempre — um pacote IPv6 para o prefixo NAT64 só chega ao IPv4 traduzido, então não existe caminho sem tradução —, e os ALGs `rtsp`, `sip`, `pptp` e `esp`, também para sempre, cada um pelo nome: não existe tradução deles entre IPv6 e IPv4 para fazer.

**IPv4 para o assinante só IPv6 (464XLAT).** O programa do assinante que só fala IPv4 passa pelo pool NAT64 através de um CLAT do lado dele, e o CLAT aprende o `nat64-prefix` pelos anúncios de roteador da interface dos assinantes: `ipv6 nd nat64 <prefixo>` naquela interface (veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)). O `commit check` recusa anunciar um prefixo que nenhum pool NAT64 traduz.

**Rotas.** Um pool NAT64 deve ao roteamento dois prefixos: o `prefix-outside`, como qualquer pool, e o `nat64-prefix`, do lado IPv6 — é para ele que os assinantes mandam o tráfego para o IPv4. Com BGP configurado, o `commit check` avisa quando nada anuncia o `nat64-prefix` na família IPv6, e o aviso traz as duas linhas que resolvem: `<prefixo> next-hop blackhole` em `router static` e `network <prefixo>` na família IPv6 do BGP. Um pool numa VRF recebe a forma da VRF: `ipv6 route <prefixo> blackhole` no bloco `vrf <nome>`, onde o `router static` (a tabela principal) não chega.

**Par de alta disponibilidade.** A comparação de mapeamento do par cobre o pool NAT64, e o failover leva o lado IPv6: um endereço IPv6 no `vrrp <vrid>` da interface dos assinantes (o link-local e o global, veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)) faz o gateway IPv6 acompanhar o mestre. Num par de laboratório o serviço voltou entre 2,8 e 4,0 segundos nas três falhas medidas (cabo do uplink, dataplane parado, dataplane morto), no mesmo endereço público e no mesmo bloco; as conexões em curso caem, como no IPv4. O `commit check` só avisa sobre o pool NAT64 quando o par não tem nenhum roteador virtual IPv6.

Quem estava atrás de uma porta pública: `show cgnat translation 203.0.113.3 44100` responde com o prefixo IPv6 do assinante, pela fórmula. O inverso: `show cgnat subscriber 2001:db8:1200:ab00::10` dá o bloco do assinante, e `show cgnat top` lista os assinantes pelo prefixo.

## Três ajustes não podem ser removidos, e a caixa diz isso

`block-size`, `policy` e `mode` **sempre têm um valor**. Não existe pool sem tamanho de bloco, sem política e sem modo - então `no block-size 512` não teria o que significar: tirar a linha não tiraria o ajuste, só faria a configuração parar de dizer o que o pool está fazendo, enquanto o pool continua fazendo. A caixa recusa e diz o que digitar no lugar:

Digitar `no block-size 512` dentro do pool é recusado, e a recusa diz o que fazer no lugar:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` e `mode` respondem do mesmo jeito, trocando o nome do campo e o que digitar no lugar: `policy interleaved|blocked` e `mode deterministic|bpa`.

Para mudar qualquer um dos três, digite o valor que você quer. São campos de mapeamento: a mudança reconstrói o pool e exige `commit remap`.

## `ports`, `vrf` e `outside-vrf` têm um estado "não dito"

Estes três aceitam `no`, e o estado para onde eles voltam não é um valor - é a **ausência** dele, que significa outra coisa:

| Comando | Para onde volta |
|---------|-----------------|
| `no ports` | a faixa de portas do próprio equipamento |
| `no vrf` | atende **todas** as VRFs, que não é a mesma resposta que `vrf 0` |
| `no outside-vrf` | deixa o tráfego traduzido onde ele já estava |

Os três também são campos de mapeamento: removê-los reconstrói o pool.

## Remover algo que não está lá é recusado

`no prefix-inside 10.0.0.0/8` num pool que não tem esse prefixo é recusado, com o prefixo escrito de volta. O pool continua com o prefixo que você queria, e quase sempre o que aconteceu foi um erro de digitação:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

Já `no timeout udp` num pool que não sobrescreve o timeout de UDP é aceito em silêncio: o estado depois é exatamente o estado pedido - este pool não sobrescreve nada.

# Exemplo completo

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```

Os campos de dentro do pool são os mesmos de sempre. O que mudou foi o caminho até ele: a forma de uma linha só (`nat cgnat pool residencial`, ou a mais antiga `cgnat pool residencial`) **não é mais aceita**, nem digitada nem num arquivo salvo. Depois de atualizar uma caixa, rode `save` antes de reiniciar: ele reescreve o arquivo já no bloco `nat` > `cgnat`, e o boot seguinte lê o arquivo inteiro.

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a página que reúne este assunto
