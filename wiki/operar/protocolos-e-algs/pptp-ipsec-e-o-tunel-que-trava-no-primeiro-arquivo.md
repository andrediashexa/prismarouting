# PPTP, IPsec e o túnel que trava no primeiro arquivo

Esta página explica como o Prisma trata VPNs PPTP e IPsec, onde estão os limites, e o sintoma mais enganoso delas: o túnel que conecta e trava no primeiro arquivo grande.


:::info
**Em poucas palavras:** o PPTP usa o Call ID no lugar da porta; chamada de entrada e GRE fragmentado não são tratados. O túnel que trava no arquivo grande é **PMTUD quebrado**; a caixa entrega o aviso ICMP, desde que o túnel tenha subido através dela.

:::

# PPTP: o Call ID faz o papel da porta

O PPTP leva os dados em **GRE**, um protocolo de túnel que não tem portas. Por isso o **Call ID** (o número que identifica a chamada) precisa fazer o papel que a porta faria.


:::info
A reescrita não muda tamanho algum, nenhum número de sequência se move, e cada mensagem é conferida por um *magic cookie* de 32 bits e pelo próprio campo de comprimento antes de um único byte ser tocado.

:::

Dois limites do PPTP que vale conhecer:

* **Chamada de entrada não é tratada.** O assinante que recebe chamadas, como concentrador, não tem mapeamento até a chamada chegar, e ela nunca chega.
* **GRE fragmentado é descartado**, porque o fragmento não traz os campos que identificam a chamada.

# O túnel que conecta e trava no primeiro arquivo

Vale conhecer este sintoma porque ele não se parece com um problema de CGNAT. O assinante vai descrevê-lo de um jeito que manda o diagnóstico para o lado errado:

> "A VPN conecta normal, eu navego na intranet, mas quando eu abro um arquivo grande trava."

O que está acontecendo é **PMTUD quebrado**. Quando um roteador no caminho não consegue carregar um pacote grande, ele devolve um ICMP *fragmentation needed* dizendo o tamanho que caberia.

Para TCP comum existe uma segunda rede de proteção: o *MSS clamp*, que você liga com `tcp-mss` no pool. Dentro de um túnel **não existe MSS para ajustar**: o ICMP é o único aviso que o assinante tem. Se ele se perder, pacotes pequenos passam, pacotes grandes somem, e nada em lugar nenhum reclama.

A caixa entrega esse ICMP de volta ao assinante, tanto para PPTP quanto para IPsec. Ela também reescreve o pacote citado dentro dele, que é a metade que importa: é por esse pacote citado que a máquina do assinante reconhece de qual conexão o aviso fala.

## O que isso exige de você

O túnel precisa ter sido estabelecido **através desta caixa**. O aviso é amarrado à chamada PPTP no momento em que o servidor a aceita, e some quando a chamada é desconectada.

Um túnel que subiu antes de a caixa entrar no caminho não tem essa amarração até reconectar. Na prática: depois de colocar a caixa no caminho, peça ao assinante para reconectar a VPN.

## Um limite honesto, só do IPsec

Dois assinantes atrás do **mesmo endereço público**, com túneis IPsec para o **mesmo gateway**, não podem ser distinguidos: nenhum campo na rede os separa. O primeiro fica com a amarração; o segundo não.

Para PPTP isso não acontece, porque o Call ID que o servidor entrega separa as duas chamadas. Quem cai nesse caso do IPsec é atendido por **NAT-T** (IPsec dentro de UDP), que é o que o CPE moderno faz sozinho.

# Sintoma, causa e o que fazer

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| VPN PPTP não conecta de jeito nenhum | ALG `pptp` desligado | confira `show cgnat alg` |
| Assinante não recebe chamada PPTP de fora | chamada de entrada não é tratada | limite do produto |
| VPN conecta e trava no arquivo grande | PMTUD dentro do túnel, túnel anterior à caixa | peça para reconectar o túnel |
| Segundo assinante do mesmo endereço público não fecha IPsec com o mesmo gateway | limite do IPsec sem NAT-T | use NAT-T no CPE |

# Ver também

* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) — a visão geral
* [Fragmentos e erros ICMP](/s/wiki/doc/fragmentos-e-erros-icmp-rAcQVfiMeX) — o PMTUD fora de túneis
