# show flowspec: as regras FlowSpec

Esta página mostra como ver as regras BGP FlowSpec que os vizinhos mandaram e o que a caixa fez com cada uma. Use ao ligar a mitigação de ataques por FlowSpec ou quando uma regra não está derrubando o que deveria.


:::info
**Em poucas palavras:** o **FlowSpec** (RFC 8955 e 8956) é um jeito de mandar, por BGP, regras de filtro ("derrube tudo de tal origem para tal porta"). **Receber não é aplicar:** nada é derrubado até você dizer, com `flowspec interface` e `flowspec peer`, de quem aceitar e onde aplicar. `show flowspec` diz o estado de cada regra; só `enforced` quer dizer que o dataplane tem a regra.

:::

# O que a tela lista

`show flowspec` lista cada regra BGP FlowSpec que o `bgpd` (o BGP do FRR) guarda:

* de qual vizinho veio;
* o que manda fazer;
* o que casa;
* o **estado**.

A família só existe para um vizinho que você ativou: `address-family ipv4 flowspec` (ou `ipv6 flowspec`) e `neighbor <endereço> activate`.

# Exemplo: de quem aceitar e onde aplicar

```
flowspec interface vppwan0
flowspec peer 10.0.0.2
flowspec peer 10.0.0.2 maximum-rules 200
flowspec maximum-rules 500
```

* `flowspec interface vppwan0` aplica as regras aceitas na entrada da `vppwan0`.
* `flowspec peer 10.0.0.2` aceita as regras desse vizinho.
* `flowspec peer 10.0.0.2 maximum-rules 200` limita esse vizinho a 200 regras.
* `flowspec maximum-rules 500` é o teto da caixa inteira.

## Os tetos

* `flowspec maximum-rules` é o teto da caixa: 1000 se nada for dito.
* `flowspec peer <endereço> maximum-rules <n>` é o teto daquele vizinho dentro dele, para um vizinho que manda milhares de regras não ocupar o lugar dos outros.
* Só conta a regra que está sendo aplicada.
* As que passam do teto aparecem como `refused`, com o motivo: `more than 200 rules from 10.0.0.2`.
* Esse limite protege o dataplane, não a memória do `bgpd`.

# Como ler o estado

| Estado | Quer dizer |
|--------|------------|
| `received` | O `bgpd` tem a regra; nenhum `flowspec peer` a aceita, ou nada foi configurado: **não está sendo aplicada** |
| `pending` | A caixa escolheu a regra e o dataplane ainda não confirmou que a tem |
| `enforced` | O dataplane **devolveu** a regra quando a caixa o leu: é derrubada na entrada de cada `flowspec interface` |
| `refused` | A regra foi recusada, e a linha `dataplane` diz por quê, com o nome do que falta |

`enforced` só aparece quando a caixa leu a regra de volta do VPP (o motor do dataplane). A caixa nunca diz "aplicada" porque pretendia aplicar.

**Quanto já casou.** Embaixo de cada regra aplicada aparece `matched <n> packets, <n> bytes; dropped <n>`, atualizado a cada 10 segundos, sem parar o tráfego. Só o redirecionamento não é contado.

# O que o dataplane sabe fazer

## Ações

| Ação | O que faz |
|------|-----------|
| `drop` | Derruba   |
| `rate-limit` | Limita a taxa, com um policer do VPP: deixa passar o que cabe e derruba o excedente (uma rajada de um décimo de segundo, nunca menos de 3000 bytes) |
| `mark` | Reescreve o DSCP e não limita nada |
| Redirecionamento para uma VRF | Manda o tráfego ser roteado pela VRF que declara `rt redirect import <rt>` em `router bgp <AS> vrf <nome>`, `address-family ipv4 unicast`. Se nenhuma ou mais de uma declarar, a regra é recusada |

A taxa e a marcação são um policer do VPP, ligado por um classificador de entrada.

## O que dá para casar

**Pelo ACL**, cada componente com **um** operando:

* prefixo de origem e de destino;
* protocolo;
* porta (de origem, de destino ou qualquer das duas);
* tipo e código ICMP;
* *um* bit de flag TCP.

**Pelo classificador de entrada do VPP**, o que o ACL não diz:

* tamanho de pacote;
* DSCP;
* tipo de fragmento;
* faixas de porta, de tamanho, de tipo e de código.

O classificador aceita até 64 sessões por regra; acima disso a regra é recusada, nunca aproximada. Ele vale para IPv4 sem opções e para IPv6, sempre sem tag de VLAN. No IPv6 ele também casa o rótulo de fluxo (*flow label*); um pacote com cabeçalho de extensão, fora o de fragmento, não casa com regra de protocolo ou porta. Uma regra de porta sem protocolo vale para TCP e UDP.

## O que é recusado ou fica pendente

* Uma regra com mais de um operando num componente (`= 53 , = 80`) é recusada, porque o FRR imprime o "e" e o "ou" do mesmo jeito e a caixa não adivinha.
* As regras de tamanho, DSCP, fragmento, faixa, taxa, marcação e redirecionamento só valem em porta Ethernet comum. Em subinterface, túnel ou loopback, são recusadas.
* Se o `traffic-steering` já usa a mesma interface, o redirecionamento fica `pending`, com o motivo.
* Uma regra com duas dessas ações juntas, ou com amostragem, é recusada.
* Redirecionamento para um IP e redirecionamento de regra IPv6 são recusados, cada um por nome.

# As proteções antes de aplicar

**Quem pode falar de qual destino.** Antes de aplicar, a caixa confere se aquele vizinho **pode** falar daquele destino (RFC 8955 e 9117). Ele precisa ser quem anuncia a rota desse destino, ou a regra precisa ter nascido dentro da sua rede (iBGP, AS path vazio). O que não passa aparece como `refused`, com o motivo.

Se o seu sistema de mitigação está em outro AS, ele não anuncia essas rotas: use `flowspec peer <endereço> validation off` só para ele.

**Dois vizinhos com a mesma regra.** Quando dois vizinhos aceitos anunciam a mesma regra, vale a ação do melhor caminho do BGP.

**Os endereços da própria caixa.**

* Uma regra cujo destino **é** um endereço da própria caixa é recusada.
* Uma cujo prefixo apenas **contém** um (o gateway da rede atacada, por exemplo) é aplicada com esse endereço liberado antes do `drop` (ou do policer), para não derrubar o BGP nem o acesso de gerência.
* Isso vale para as regras do classificador também. Até a 0.162.6, elas não tinham essa proteção.

# Quando a regra sai

* A regra sai do dataplane em até uma volta do vigia (10 s) depois que o vizinho a retira ou que a sessão cai.
* Uma caixa em que o `bgpd` não responde diz que **não responde**, e isso é diferente de `no FlowSpec rule received`.


:::warning
**Limite do FRR:** uma regra que o próprio `bgpd` não consegue ler (por exemplo, um operando `!=` numa porta) faz o FRR 10.7.1 derrubar a sessão do vizinho com um erro de UPDATE. Isso é do FRR, e a caixa não consegue evitar.

:::

# O histórico das regras

Para saber o que aconteceu e quando, use `show log kind flowspec`. Cada regra aplicada, recusada ou retirada vira um evento, com o vizinho, a regra e o motivo. Mais de 10 regras do mesmo vizinho mudando juntas viram um evento só, com a quantidade.

# Ver também

* [show log: o que aconteceu na caixa](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) — o registro de eventos
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
