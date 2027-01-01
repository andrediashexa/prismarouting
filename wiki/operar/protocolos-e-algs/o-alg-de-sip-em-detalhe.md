# O ALG de SIP em detalhe

Esta página explica o que o ALG de SIP faz e o que ele deixa em paz. É o ALG que mais gera dúvida em chamados de VoIP.


:::info
**Em poucas palavras:** o ALG trata só **SIP sobre UDP, porta 5060**, e só reescreve um endereço IPv4 igual ao endereço privado do próprio assinante. Tudo o mais passa como entrou. SIP sobre TCP e sobre TLS não é tratado.

:::

# Por que o detalhe importa

A indústria caminhou no sentido contrário dos ALGs: provedores de VoIP rotineiramente pedem que o cliente **desligue** o SIP ALG do CPE. Um ALG que interpreta o SDP errado produz áudio de um lado só e registro que cai, falhas mais difíceis de diagnosticar do que as que ele evitaria.

O **SDP** é a parte da mensagem SIP que diz para onde mandar o áudio (endereço e porta da mídia).

# A regra única

O ALG trata o SIP **sobre UDP, na porta 5060**, e é construído em cima de uma regra só: **ele só reescreve um endereço IPv4 literal igual ao endereço privado do próprio assinante.** Tudo o mais sai como entrou.

Dessa regra saem, de graça, as três coisas que costumam dar errado:

* **Telefone que já sabe o endereço público dele** (fez STUN, ou aprendeu pelo `rport`) coloca o endereço público no `Via`, no `Contact` e no SDP. Nada disso bate com o endereço privado, então nada é reescrito: as duas travessias de NAT não brigam. É exatamente o caso que costuma virar "o ALG quebrou meu telefone".
* **Resposta que o assinante envia** carrega o `Via` de quem ligou, não o dele. O endereço não bate, então não é tocado.
* **Mensagem que ele não consegue interpretar inteira** passa **intocada** e é contada. Nunca é reescrita pela metade.

# O que ele reescreve, na saída

| Campo | Vira |
|-------|------|
| `Via` (o primeiro) | endereço público:porta pública |
| `Contact` | endereço público:porta pública |
| `c=IN IP4` do SDP | endereço público |
| `m=` do SDP | uma **porta par reservada**, com a de cima guardada para o RTCP |
| `Content-Length` | recalculado quando o corpo mudou de tamanho |

Regras das portas de mídia:

* cada par RTP/RTCP reservado espera o primeiro pacote pelo tempo do timeout `alg-expect` do pool, **60 segundos por padrão**, e é liberado se nada chegar;
* um corpo SDP abre no máximo **quatro fluxos de mídia**: uma oferta com mais é recusada inteira, em vez de mapeada pela metade;
* os pares são reservados só no sentido de saída, então nada que chegue de fora consegue gastar as portas de um assinante.

Na volta, ele devolve o `Via` da **resposta** exatamente como o telefone tinha escrito. Sem isso, o próprio telefone descartaria a resposta da chamada que ele mesmo fez.

# O que ele não toca, de propósito

| Campo | Por quê |
|-------|---------|
| `From`, `To`, `Call-ID` | são identidades, não lugares, e é por elas que o registro autentica |
| `Route`/`Record-Route` | são do proxy |
| `o=` do SDP | identifica a sessão, não é destino |
| `received=`/`rport=` | são o outro lado dizendo a verdade sobre o que viu |


:::warning
**SIP sobre TCP não é tratado**, e isso é decisão, não esquecimento. Mensagem SIP em TCP é um fluxo: um analisador que enxerga um segmento não enxerga o fim da mensagem, e um INVITE com SDP passa de um segmento com frequência. Conexão TCP na porta 5060 atravessa o equipamento como qualquer outra, sem ALG nenhum. SIP sobre TLS (porta 5061) ninguém consegue tocar.

:::

# Sintoma, causa e o que fazer

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| VoIP registra, mas ninguém liga para o assinante, ou chamada sem áudio | ALG `sip` desligado, ou SIP sobre TCP | confira `show cgnat alg` e o transporte do telefone |
| `SIP message not understood, left untouched` subindo em `show cgnat drops` | equipamento com formato que o ALG recusa tocar | capture o pacote; o ALG não reescreve na dúvida |
| Provedor de VoIP pede para desligar o ALG | telefone já faz a própria travessia | `alg sip off` no pool (veja [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)) |

# Ver também

* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) — a visão geral e como ligar e desligar
* [Limites por assinante](/s/wiki/doc/limites-por-assinante-xGMs42dstU) — por que mapeamentos de ALG não são recusados pelos limites
