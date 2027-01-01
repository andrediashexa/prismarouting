# Pool NAT64: assinantes só IPv6

Esta página mostra o pool NAT64: o assinante que só tem IPv6 alcança servidores IPv4 pelo mesmo espaço público do CGNAT. Mostra onde ele fica na VTY e o que nele é diferente de um pool IPv4.


:::info
**Em poucas palavras:** um pool com `prefix-inside` IPv6 é um pool NAT64 (RFC 6146). Ele fica em `nat` > `nat64`, não em `cgnat`. O assinante é o **prefixo delegado**, e cada um recebe um bloco de portas como no CGNAT IPv4.

:::

# Por que o assinante é um prefixo

O assinante é o **prefixo delegado**, não um endereço. Um /128 dentro de um /64 muda com as extensões de privacidade do IPv6. O prefixo é o que o RADIUS atribui a uma pessoa.

# Exemplo completo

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

* Cada /56 de `2001:db8:1200::/40` recebe um bloco de 2048 portas, pela mesma fórmula do modo determinístico.
* O assinante fala com `64:ff9b:1:c000:2:200::` e o servidor `192.0.2.2` vê o endereço público e uma porta do bloco desse assinante.
* Com o prefixo bem conhecido `64:ff9b::/96` (o padrão), endereços IPv4 não globais — privados, de documentação, de laboratório — não são alcançáveis, como manda a RFC 6052.

`subscriber-length` e `nat64-prefix` são campos de **mapeamento**: mudar qualquer um reconstrói o pool.


:::warning
**O pool NAT64 fica em** `**nat**` **>** `**nat64**`**, não em** `**cgnat**`**.** Escrito dentro de `cgnat`, como nas versões 0.150.0 a 0.150.11, ele é recusado no `commit check` e ao carregar o arquivo salvo, com a forma nova na mensagem. Reescreva o pool em `nat64` antes de atualizar a caixa.

:::

* Em `nat64` só existem pools. Interfaces, logging, timeouts e memória continuam em `cgnat`, valendo para os dois tipos de pool.
* Um nome de pool é um pool só, nos dois níveis.

# Telas e comandos só do NAT64

| Comando | O que faz |
|---------|-----------|
| `show nat64 pool` | mostra os pools NAT64 |
| `show nat64 subscriber <IPv6>` | mostra um assinante NAT64 |
| `show nat64 translation <público> <porta>` | quem estava atrás de um endereço público e porta |
| `clear nat64 subscriber <IPv6>` | limpa um assinante NAT64 |

O `show cgnat` continua mostrando a caixa inteira, NAT44 e NAT64:

* `show cgnat translation 203.0.113.3 44100` responde com o prefixo IPv6 do assinante, pela fórmula.
* `show cgnat subscriber 2001:db8:1200:ab00::10` dá o bloco do assinante.
* `show cgnat top` lista os assinantes pelo prefixo.

# O que vale igual, e o que muda

**Determinístico ou BPA.** Em `mode bpa`, com `max-blocks`, `initial-allocation` e `block-stride`, o pool NAT64 aloca blocos sob demanda como um pool IPv4. Cada alocação e liberação sai no log nomeando o assinante pelo prefixo delegado (veja [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq)).

**Valem igual:** `reserve`, `tcp-mss`, `vrf` e `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts e `filter`. Com duas diferenças:

* O `tcp-mss auto` fica 20 bytes abaixo do de um pool IPv4, porque o cabeçalho IPv6 do lado do assinante é 20 bytes maior.
* O `vrf` de um pool NAT64 é uma tabela IPv6: dois clientes podem ter o mesmo prefixo interno em VRFs diferentes, cada um com o seu pool.

**Encaminhamento de porta para um host IPv6.** O `forward` aponta para um host do prefixo do assinante, e quem está na internet IPv4 alcança esse host pela porta pública:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

A porta pública tem de estar no bloco do próprio assinante, como num pool IPv4. Um segundo host do mesmo prefixo com a mesma porta privada é recusado.

**ALG:** só o `ftp`, que traduz o `EPSV` e o `EPRT` de um cliente IPv6 para o `PASV` e o `PORT` de um servidor IPv4 (RFC 6384). Num pool NAT64 ele vem **desligado** até você escrever `alg ftp on` (veja [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)).

**Recusados para sempre num pool NAT64:**

* `bypass` — um pacote IPv6 para o prefixo NAT64 só chega ao IPv4 traduzido, então não existe caminho sem tradução;
* os ALGs `rtsp`, `sip`, `pptp` e `esp`, cada um pelo nome — não existe tradução deles entre IPv6 e IPv4 para fazer;
* prefix-list nos lados do pool.

# IPv4 para o assinante só IPv6 (464XLAT)

O programa do assinante que só fala IPv4 passa pelo pool NAT64 através de um **CLAT** do lado dele (um tradutor no roteador do cliente). O CLAT aprende o `nat64-prefix` pelos anúncios de roteador da interface dos assinantes: `ipv6 nd nat64 <prefixo>` naquela interface (veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)). O `commit check` recusa anunciar um prefixo que nenhum pool NAT64 traduz.

# Rotas

Um pool NAT64 deve ao roteamento dois prefixos:

* o `prefix-outside`, como qualquer pool;
* o `nat64-prefix`, do lado IPv6 — é para ele que os assinantes mandam o tráfego para o IPv4.

Com BGP configurado, o `commit check` avisa quando nada anuncia o `nat64-prefix` na família IPv6. O aviso traz as duas linhas que resolvem: `<prefixo> next-hop blackhole` em `router static` e `network <prefixo>` na família IPv6 do BGP. Um pool numa VRF recebe a forma da VRF: `ipv6 route <prefixo> blackhole` no bloco `vrf <nome>`, onde o `router static` (a tabela principal) não chega.

# Par de alta disponibilidade

A comparação de mapeamento do par cobre o pool NAT64, e o failover leva o lado IPv6. Um endereço IPv6 no `vrrp <vrid>` da interface dos assinantes (o link-local e o global, veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)) faz o gateway IPv6 acompanhar o mestre.

Num par de laboratório o serviço voltou entre 2,8 e 4,0 segundos nas três falhas medidas (cabo do uplink, dataplane parado, dataplane morto), no mesmo endereço público e no mesmo bloco. As conexões em curso caem, como no IPv4. O `commit check` só avisa sobre o pool NAT64 quando o par não tem nenhum roteador virtual IPv6.

# Ver também

* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) — o pool NAT64 posto no ar: rotas, PREF64, DNS64, registros e o par
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a visão geral
