# Comportamento NAT e compatibilidade

Esta página diz se as aplicações dos seus assinantes vão funcionar atrás deste CGNAT, e o que muda quando você aperta a filtragem. É para quem recebe chamado de jogo, câmera, VoIP ou peer-to-peer.


:::info
**Em poucas palavras:** o Prisma é **full cone**: a porta externa de um assinante é a mesma para qualquer destino, qualquer host pode responder a ela, e um assinante alcança outro pelo endereço público. Todo o tráfego de um assinante sai, sempre que possível, pelo mesmo endereço público.

:::

# Este equipamento é full cone

**Full cone** é o comportamento de NAT mais amigável para as aplicações: uma vez aberta, a porta externa do assinante funciona como uma porta fixa dele, com qualquer destino. São três propriedades, e as três estão presentes:

| Propriedade | RFC 4787 | O que significa na prática |
|-------------|----------|----------------------------|
| Mapeamento independente do destino | REQ-1    | um socket interno mantém a mesma porta externa com quem quer que ele fale |
| Filtragem independente do destino | REQ-8    | qualquer host pode alcançar um mapeamento aberto |
| Hairpinning | REQ-9    | um assinante alcança outro pelo endereço público |

Isso não é promessa: cada uma é verificada **em cima do pacote**. A terceira é verificada entregando um pacote vindo de um host com quem o assinante nunca falou.

# Um assinante, um endereço público

Uma quarta propriedade é o **pareamento de endereço** (RFC 4787 REQ-2, que a RFC 6888 torna o padrão exigido de um CGN): todo o tráfego de um assinante sai pelo **mesmo** endereço público.

Por que importa: um assinante que manda de um endereço e recebe em outro quebra as aplicações que conferem de onde veio a resposta. Elas enxergam dois pares diferentes onde há um só.

| Onde | Como fica |
|------|-----------|
| pool determinístico sem `reserve` | sempre pareado: o assinante tem um bloco só, e a fórmula o põe num endereço só |
| pool dinâmico, ou determinístico com `reserve` | **preferência**, não regra (veja abaixo) |

No segundo caso, quando o assinante enche o bloco e ganha outro (até `max-blocks`), ou recebe vários de uma vez com `initial-allocation`, a caixa procura primeiro um bloco livre no endereço público que ele já usa. Se não há, pega um em outro endereço em vez de recusar, porque recusar custaria tráfego ao cliente.

Por ser preferência, a caixa mostra a taxa do **seu** pool em vez de prometer uma. Em `show cgnat blocks`, todo pool em que um assinante pode ganhar mais de um bloco traz uma linha começando por `RFC 4787 REQ-2 paired:`, com quantas extensões caíram no endereço do próprio assinante contra o total. Uma taxa longe de "todas" indica um pool apertado de endereços públicos, não um defeito: é o número a levar para a conversa sobre capacidade.

# O limite honesto

A sessão lembra **um** endereço remoto, atualizado a cada pacote de saída. Uma porta de origem reusada para dois remotos só aceita resposta do mais recente.

É uma aproximação, e está dita porque quem opera precisa saber onde ela para. Rastrear o conjunto de remotos exigiria guardar estado por remoto num caminho de dados cujo propósito é justamente não ter nenhum.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [Hairpinning: um assinante alcançando outro](/s/wiki/doc/hairpinning-um-assinante-alcancando-outro-471D0LBZIs) | Por que algo funciona da rua mas não do vizinho do mesmo provedor |
| [Filtragem: quem pode responder](/s/wiki/doc/filtragem-quem-pode-responder-bHUDm3TWbc) | `endpoint-independent` ou `address-dependent`, e o custo de cada um |
| [Fragmentos e erros ICMP](/s/wiki/doc/fragmentos-e-erros-icmp-rAcQVfiMeX) | Falhas intermitentes, "alguns sites não carregam" e `traceroute` que não funciona |

# Sintoma, causa e o que fazer

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| Câmera ou servidor em casa funciona para todos, menos para clientes do mesmo provedor | hairpinning    | veja [Hairpinning](/s/wiki/doc/hairpinning-um-assinante-alcancando-outro-471D0LBZIs) e `show cgnat drops` |
| Aplicação de entrada (jogo, peer-to-peer) parou depois de mudar o filtro | `filter address-dependent` | veja [Filtragem](/s/wiki/doc/filtragem-quem-pode-responder-bHUDm3TWbc) |
| Aplicação estranha o endereço de origem | assinante saindo por dois endereços públicos | confira a linha `RFC 4787 REQ-2 paired:` em `show cgnat blocks` |
| DNS grande, VPN ou jogo falham de vez em quando | fragmentos     | veja [Fragmentos e erros ICMP](/s/wiki/doc/fragmentos-e-erros-icmp-rAcQVfiMeX) |
| Conexão abre e trava no primeiro pacote grande | PMTUD (aviso ICMP de tamanho) | veja [Fragmentos e erros ICMP](/s/wiki/doc/fragmentos-e-erros-icmp-rAcQVfiMeX) |

# Como conferir

```
show cgnat subscriber <ip-interno>
show cgnat drops
show cgnat blocks
```

* Se uma aplicação de entrada não funciona, `show cgnat drops` separa o motivo: pacote sem sessão na porta é contado à parte de um hairpin que deu certo.
* Se a queixa é de uma aplicação que estranha o endereço de origem, a linha `RFC 4787 REQ-2 paired:` de `show cgnat blocks` diz quanto do pool está pareado.

# Ver também

* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) — quando o problema não é filtragem, é o protocolo carregar endereço no payload
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — os blocos estendidos, de onde vem a taxa de pareamento
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — `filter` e os demais campos aplicados no lugar
* [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf) — a outra causa comum de "desconecta sozinho"
