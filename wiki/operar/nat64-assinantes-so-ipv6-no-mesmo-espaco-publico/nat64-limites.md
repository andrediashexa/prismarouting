# NAT64: limites

Esta página lista o que um pool NAT64 não aceita, e por quê. O `commit check` recusa pelo nome o que um pool NAT64 não aceita.

# O que é recusado

| O que | Por quê |
|-------|---------|
| `bypass` é recusado, para sempre | um pacote IPv6 para o prefixo NAT64 só chega ao IPv4 traduzido; não existe caminho sem tradução para um bypass nomear |
| Todo ALG exceto FTP é recusado, para sempre | RTSP e SIP carregam endereços no corpo, que nenhuma RFC traduz entre IPv6 e IPv4. PPTP usa GRE e IPsec usa ESP, que o NAT64 stateful não carrega. IPsec atravessa como NAT-T em UDP 4500, sem ALG |
| `prefix-list-inside` e `prefix-list-outside` são recusados | são conjuntos IPv4; os lados de um pool NAT64 são os prefixos dele |
| Um lado de dentro com IPv4 e IPv6 juntos é recusado | um pool NAT44 e um pool NAT64 são dois pools |
| `prefix-outside` IPv6 é recusado | o lado de fora é sempre IPv4 |
| Um endereço público pertence a um pool só | NAT44 ou NAT64, nunca os dois |

Um **ALG** é um ajudante que lê o conteúdo de protocolos que carregam endereços dentro da mensagem, para traduzi-los também.

# Como o tráfego se comporta

| O que | Por quê |
|-------|---------|
| Uma sessão NAT64 custa cerca de um terço a mais de memória que uma IPv4 | a chave interna carrega o endereço IPv6 inteiro |
| Pacote não solicitado na porta pública é descartado e contado como `no session`, sem resposta | como num pool IPv4 |
| Datagrama IPv4 fragmentável que passaria de 1280 bytes em IPv6 é cortado em 1280 | o caminho até o assinante não é conhecido como maior que isso |

A tradução segue a RFC 7915:

* TCP e UDP (um UDP IPv4 com checksum zero ganha checksum, porque IPv6 não aceita zero);
* ICMP echo nos dois sentidos;
* erros ICMP, com o pacote citado também traduzido;
* fragmentos nos dois sentidos.

# Ver também

* [NAT64: os campos do pool](/s/wiki/doc/nat64-os-campos-do-pool-j8fV7cUcNj)
* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)
