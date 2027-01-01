# NAT64: os campos do pool

Esta página é a referência dos campos de um pool em `nat` > `nat64`: o que cada um faz e quais derrubam sessões quando mudam.

# O que fica em `nat64` e o que fica em `cgnat`

`nat64` guarda pools e nada mais. As interfaces, o logging, os timeouts e a memória continuam em `cgnat`, compartilhados pelos dois tipos de pool.

Um nome de pool é um pool só nos dois níveis: não existe `v6` em `cgnat` e outro `v6` em `nat64`.

# Os campos

| Campo | O que faz por você |
|-------|--------------------|
| `prefix-inside <prefixo IPv6>` | os prefixos dos assinantes; pode repetir. IPv6 é o que torna o pool NAT64, e um lado de dentro é de uma família só |
| `subscriber-length <32-128>` | o comprimento do prefixo de um assinante. Obrigatório num pool NAT64; nenhum `prefix-inside` pode ser mais longo que ele |
| `nat64-prefix <prefixo IPv6>` | onde ficam os destinos IPv4 (RFC 6052); `no nat64-prefix` volta para `64:ff9b::/96` |
| `prefix-outside <prefixo IPv4>` | o espaço público, como num pool IPv4; nunca IPv6 |
| `block-size`, `ports`, `policy` | o bloco de cada assinante, pela mesma fórmula de um pool IPv4 |
| `mode deterministic` ou `mode bpa` | bloco por fórmula ou sob demanda. Em `mode bpa` valem `max-blocks`, `initial-allocation` e `block-stride`, como num pool IPv4 |
| `reserve` | blocos extras para quem enche o seu, num pool determinístico; registrados pelo prefixo |
| `forward <proto> <porta> to <host IPv6> <porta>` | prende uma porta pública do bloco do assinante a um host do prefixo dele. Veja [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) |
| `tcp-mss` | ajuste do MSS nos dois sentidos; `auto` fica 20 abaixo do IPv4, o tamanho a mais do cabeçalho IPv6 |
| `vrf`, `outside-vrf` | a tabela IPv6 dos assinantes e a tabela IPv4 por onde o tráfego traduzido sai. Dois clientes podem ter o mesmo prefixo interno e o mesmo prefixo NAT64 em VRFs diferentes |
| `max-sessions`, `max-session-rate`, `utilisation-alarm` | os mesmos limites e o mesmo alarme de um pool IPv4 |
| `alg ftp on` | FTP64 (RFC 6384): traduz EPSV/EPRT do cliente IPv6 para PASV/PORT do servidor IPv4. **Desligado a menos que você peça**, ao contrário dos ALGs IPv4 |

O **MSS** é o tamanho máximo de dado que o TCP põe num pacote. Uma **VRF** é uma tabela de rotas separada dentro da mesma caixa.


:::warning
**Mudar o mapeamento reconstrói o pool e derruba as sessões dele.** Isso vale para prefixos, `subscriber-length`, `nat64-prefix`, `block-size`, `ports`, `policy`, `mode`, `reserve` ou VRF, como num pool IPv4. Veja [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

:::

# Ver também

* [NAT64: limites](/s/wiki/doc/nat64-limites-FaVsECqaB0)
* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd)
