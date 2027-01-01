# Fragmentos e erros ICMP

Esta página explica duas causas de falhas difíceis de diagnosticar: pacotes fragmentados e avisos de erro ICMP. As duas a caixa já trata sozinha; aqui você vê o que procurar quando o sintoma aparece.


:::info
**Em poucas palavras:** a caixa liga cada fragmento à sessão certa e reescreve o pacote que vai dentro dos erros ICMP, com os checksums corretos. Não há nada a configurar. Para TCP, `tcp-mss` no pool é uma proteção a mais.

:::

# Fragmentos

Um pacote grande pode ser cortado em **fragmentos** no caminho. Só o primeiro fragmento leva o **cabeçalho de camada 4** (onde ficam as portas). Os outros não têm porta para casar com uma sessão.

Sem tratamento, esses fragmentos são descartados, e DNS grande, VPN e jogos quebram **de forma intermitente**, o sintoma mais difícil de diagnosticar que existe.

A caixa faz uma **remontagem virtual rasa**: guarda as portas do primeiro fragmento e as anexa aos seguintes. Não há nada a configurar; está ligada no caminho.


:::info
Esse tratamento tem um modo de falha caro: se as portas guardadas forem lidas na ordem de bytes errada, o nó não encontra a sessão e abre outra, **queimando uma porta por fragmento**. Um assinante que fragmenta muito esgota o próprio bloco sozinho. Se você vir um assinante consumindo portas sem tráfego que justifique, é a primeira hipótese a checar.

:::

# Erros ICMP: por que alguns sites não carregam

Um erro ICMP (*fragmentation needed*, *time exceeded*, *destination unreachable*) não é um pacote sobre si mesmo. Ele carrega **dentro dele** uma cópia do pacote que causou o erro, e é essa cópia embutida que diz de qual sessão ele fala. O endereço ali dentro é o do assinante, privado, escrito antes da tradução.

Uma caixa que traduz o cabeçalho de fora e ignora o de dentro entrega ao assinante um aviso sobre uma conexão que ele não reconhece. A pilha dele descarta, e o aviso se perde. Duas coisas quebram:

| O que se perde | O sintoma que chega ao suporte |
|----------------|--------------------------------|
| PMTUD (*fragmentation needed*) | "alguns sites não carregam": a conexão abre, troca pouco e trava no primeiro pacote grande |
| *time exceeded* | o `traceroute` do assinante para de funcionar |

**PMTUD** é o mecanismo pelo qual o computador descobre o maior pacote que cabe no caminho: um roteador que não consegue passar o pacote devolve um *fragmentation needed* dizendo o tamanho que caberia.

Esta caixa reescreve o pacote embutido. E reescreve junto o que quase todo mundo esquece: o **checksum do ICMP cobre o pacote embutido inteiro**, inclusive o checksum do cabeçalho IP que está lá dentro. Traduzir com o checksum errado é pior do que não traduzir: a pilha do assinante descarta o pacote, o PMTUD continua quebrado, e o contador do equipamento diz que deu certo.


:::info
Para TCP comum existe uma segunda rede de proteção, o *MSS clamp* (`tcp-mss` no pool), que evita o problema antes de ele precisar de aviso. **Dentro de um túnel não existe MSS para ajustar**, e ali o erro ICMP é o único sinal que o assinante tem. Esse caso está detalhado em [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7), com o que ele exige de você e onde ele para.

:::

# Sintoma, causa e o que fazer

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| Assinante consome portas sem tráfego que justifique | fragmentos abrindo sessão nova cada um | é a primeira hipótese a checar: confira as sessões em `show cgnat subscriber <ip-interno>` |
| Conexão TCP trava no primeiro pacote grande | PMTUD          | confira se o pool tem `tcp-mss` |
| VPN conecta e trava no primeiro arquivo grande | PMTUD dentro do túnel | veja [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) |

# Ver também

* [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) — a visão geral
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o campo `tcp-mss`
