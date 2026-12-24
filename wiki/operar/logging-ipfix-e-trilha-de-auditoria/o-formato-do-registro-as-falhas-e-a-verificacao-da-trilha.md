# O formato do registro, as falhas e a verificação da trilha

O formato do registro, o que acontece quando a caixa para ou cai e como verificar que a trilha não foi adulterada. Esta página faz parte de [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).

# O formato do registro (RFC 8158)

Cada registro exportado tem estes campos:

| IE  | Nome | Bits | Obrigatório | Conteúdo |
|----:|------|-----:|-------------|----------|
| 323 | `observationTimeMilliseconds` | 64   | sim         | instante do evento, em UTC |
| 230 | `natEvent` | 8    | sim         | 16, 17 ou 12 |
| 8   | `sourceIPv4Address` | 32   | sim         | endereço do assinante |
| 225 | `postNATSourceIPv4Address` | 32   | sim         | endereço público atribuído |
| 361 | `portRangeStart` | 16   | sim         | início do bloco |
| 362 | `portRangeEnd` | 16   | não         | fim do bloco |
| 283 | `natPoolId` | 32   | não         | índice do pool |

E um **segundo template**, com dois campos, que carrega o marcador de reinício:

| IE  | Nome | Bits | Conteúdo |
|----:|------|-----:|----------|
| 323 | `observationTimeMilliseconds` | 64   | instante em que o marcador foi escrito |
| 160 | `systemInitTimeMilliseconds` | 64   | instante em que esta encarnação do dataplane começou |


:::warning
**Registros coletados por TCP em versões até a 0.34.0 têm esse campo errado.** Eles carregavam segundos desde o boot do VPP em vez da hora do dia — o coletor decodificava uma alocação como `00:00:05`. O exportador UDP, carregando os mesmos eventos, decodificava a hora certa.

Três consequências, e a terceira é a que importa para guarda legal:

* registros de boots diferentes **não são ordenáveis**, porque o relógio volta a zero a cada reinício e o log anda para trás;
* os dois transportes não podiam se corroborar, que é a única razão de rodar os dois;
* **um pedido que nomeia uma hora do dia — que é todo pedido que este log existe para responder — não podia ser resolvido.**

Corrigido na **0.35.0**. Um log já coletado por TCP pode ser reparado se a hora de boot da caixa for conhecida; **nada recupera a ordenação entre reinícios**. Se você opera modo BPA e coletou por TCP em versão anterior, trate isso como um problema de retenção, não de cosmética.

:::

**Assinante de um** [**pool NAT64**](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) tem um template próprio, porque o IPFIX não tem campo que seja "um endereço IPv4 ou IPv6". É a mesma tabela com o endereço IPv6 no lugar do IPv4, como manda a seção 4.6.10 da RFC 8158 — mais o tamanho do prefixo, que a RFC não lista e esta caixa precisa: o assinante é o prefixo delegado, e só o endereço nomearia um /128 dele.

| IE  | Nome | Bits | Conteúdo |
|----:|------|-----:|----------|
| 27  | `sourceIPv6Address` | 128  | o prefixo delegado do assinante, endereço de rede |
| 29  | `sourceIPv6PrefixLength` | 8    | o tamanho dele, o `subscriber-length` do pool |

Os outros campos são os mesmos e na mesma ordem. No syslog o assinante sai como prefixo, `subscriber="2001:db8:1200:ab00::/56"`. Um pool NAT64 determinístico não registra bloco nenhum, como o IPv4: a trilha de configuração guarda o prefixo IPv6 interno, o `subscriber-length` e o `nat64-prefix`, e com eles a fórmula responde por qualquer instante.

Os três valores de `natEvent` usados:

| Valor | Evento |
|------:|--------|
| **16** | bloco alocado (inclui extensão) |
| **17** | bloco liberado |
| **12** | portas esgotadas (um por assinante a cada 10 segundos) |

# Por que a liberação é obrigatória

Este é o ponto mais fácil de perder, e ele muda a resposta jurídica.

```mermaid
sequenceDiagram
    participant B as Bloco B
    Note over B: t0 — alocado ao assinante X → registro
    Note over B: t1 — liberado por ociosidade → REGISTRO OBRIGATÓRIO
    Note over B: t2 — alocado ao assinante Y → registro
```

Um juiz pergunta quem segurava (IP, porta em B) em **t1.5**. A consulta natural — *"a última alocação antes desse instante"* — responde **X**.


:::warning
Está errado: em t1.5 ninguém segurava aquele bloco. O provedor entregaria um assinante inocente.

Em t0.5 e t2.5 a mesma consulta acerta. O erro aparece **só na lacuna**, que é exatamente onde ninguém testa.

:::

Por isso o `natEvent 17` na liberação é correção, não capricho.

# Quando a caixa para, e quando ela cai

A mesma lacuna aparece no reinício, e por um motivo mais comum do que a ociosidade: **todo reboot planejado** deixaria para trás um bloco segurado no instante da parada, sem liberação nenhuma.

O pacote de atualização **não** passa por aqui: ele troca os arquivos e não reinicia nada, então os blocos do dataplane antigo são fechados quando você o reiniciar, no horário que escolher. A reinstalação pela mídia passa, porque começa parando a caixa.

## Parada planejada

Uma parada ordenada do dataplane - `system dataplane restart`, `system reboot`, `system shutdown` - **libera todos os blocos antes de sair**. Sai um `natEvent 17` por bloco ainda segurado, em todo transporte ligado, carimbado com o **instante da parada**.

O mesmo vale para um pool apagado, ou trocado por uma mudança de prefixo ou de tamanho de bloco: cada bloco que ele segurava é fechado com um `natEvent 17` no instante da mudança, antes de o pool deixar de saber de quem era.

O instante é o da parada e não um anterior de propósito: a caixa não observou o momento em que o bloco deixou de ser usado, e um registro que chutasse esse momento seria um registro inventado.

## Quando o coletor está atrasado na hora da parada

As liberações são escritas no instante da parada, mas o coletor pode não estar pronto para recebê-las todas de uma vez. Dois casos, e o segundo é o comum:

* um coletor lento, ou que parou de ler sem fechar a conexão;
* uma caixa com **muitos blocos segurados**. A parada escreve uma liberação por bloco, de uma só vez, e isso é mais do que cabe no socket em uma passada.

Nos dois casos os bytes que sobraram **não são perdidos** enquanto houver onde escrever: vão para um arquivo no disco da própria caixa, `/var/log/prisma-routing/ipfix-spill.bin` para o IPFIX sobre TCP e `/var/log/prisma-routing/syslog-spill.bin` para o syslog, e voltam na próxima conexão com o coletor, na ordem em que foram escritos. São os mesmos arquivos que cobrem um coletor fora do ar, e cada um para no seu teto.

O que isso muda para quem opera:

* depois de um reboot, parte das liberações pode chegar ao coletor **alguns segundos depois de a caixa voltar**, e não no instante da parada. O carimbo de cada registro continua sendo o instante da parada, que é o que responde a uma ordem judicial;
* enquanto a exportação por TCP não voltar a conectar, o arquivo fica no disco. Uma caixa desligada em definitivo deixa esses registros lá - copie o arquivo antes de descomissionar;
* o estado da exportação mostra, por transporte, quantos bytes foram para o arquivo, quantos já voltaram e quantos foram descartados. Descarte só acontece quando não há onde escrever ou quando o arquivo chegou ao seu teto, e é contado - nunca silencioso. Um descarte na própria parada, quando o contador morre junto com o processo, é dito no registro do sistema com quantos bytes não puderam ser escritos.

```
show cgnat logging
```


:::info
Medido com o coletor lendo normalmente e 4001 blocos segurados: 70 kB de liberações ainda estavam no buffer de saída no instante em que o processo terminou, cerca de 1500 registros. Todos chegaram ao coletor no reinício seguinte.

:::

## Queda de energia

Uma caixa que perde energia, que é morta pelo kernel por falta de memória ou que entra em pânico **não emite nada** - e não há o que fazer a respeito: não existe instante em que ela poderia ter escrito o registro. As alocações dela ficam abertas.

É por isso que a parada ordenada sozinha **não** resolve o problema. Ela fecha os casos que a caixa viu chegando, e deixaria quem lê o log convencido de que toda alocação aberta é uma alocação em vigor - errando justamente nas caixas que caíram.

## O marcador de reinício

Para separar os dois casos, a caixa anuncia **quando esta encarnação do dataplane começou**, em um segundo template, no campo `systemInitTimeMilliseconds` (IE 160) - que o IANA registra exatamente como *"o instante absoluto da última (re)inicialização do dispositivo IPFIX"*. O anúncio sai a cada 30 segundos no UDP, e uma vez por boot, no começo do fluxo, no TCP e no syslog — e mais uma vez logo depois de entregue um transbordo cujo teto descartou registros, já que o anúncio pode ter estado entre eles.

Com isso, uma alocação sem liberação passa a ter três leituras, e não duas:

| O que o coletor tem | Leitura |
|---------------------|---------|
| alocação e liberação | o assinante segurou aquelas portas entre os dois instantes - resposta exata |
| alocação sem liberação, e o valor do marcador **não** mudou depois | **ainda em vigor**: o assinante segura aquelas portas agora |
| alocação sem liberação, e o marcador anunciou um valor **novo** depois | **terminou naquele reinício**: a caixa caiu segurando o bloco e não observou o fim. A resposta honesta é a janela entre o último registro da encarnação anterior e o novo instante de início - não um instante |


:::info
O valor do marcador é **latched** no início do processo e não é recalculado. O que importa é que ele **mude** quando o processo é substituído; um valor recalculado a cada envio pularia a cada ajuste de relógio e seria lido como um reinício que não houve.

Em compensação, uma caixa cujo relógio ainda estava errado quando o dataplane subiu carrega um valor absoluto errado até ser reiniciada. Ele continua diferente do da encarnação anterior, que é para o que o coletor o lê.

:::


:::warning
**Um coletor que não conhece o IE 160 continua vendo alocações abertas e não consegue distingui-las.** Isso não é defeito da caixa: os registros saem, o segundo template é anunciado junto com o primeiro, e quem decodifica é o coletor. Ao escolher ou configurar um coletor para guarda legal, confirme que ele guarda o `systemInitTimeMilliseconds` por exportador e reprocessa as alocações abertas quando esse valor muda.

:::

## Conferindo

A linha do marcador aparece no estado da exportação, com o template que o carrega, quantos já saíram e o instante de início desta encarnação:

```
show cgnat logging
```

Se o número de marcadores enviados não sai do zero com a exportação ligada, o coletor não tem como separar os dois casos acima - trate como a exportação estar quebrada, não como cosmética.

# Verificando que a trilha não foi adulterada

Cada entrada da trilha carrega um número de sequência e um resumo SHA-256 sobre **o resumo anterior e o próprio texto**. Mudar um byte muda o resumo daquela entrada e de todas as seguintes — uma alteração não pode ser feita "fechar" só corrigindo a linha em que está.

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

Três formas de uma trilha estar errada, e elas são reportadas **separadamente**:

| O que foi feito | O que é reportado |
|-----------------|-------------------|
| o texto de uma entrada foi alterado | `BROKEN at entry 2` — a entrada inteira, e que ela não bate com o próprio resumo |
| uma entrada foi removida do meio | `BROKEN before entry 4` — a sequência pula de 2 para 4 |
| entradas foram removidas do fim | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

A **sequência é conferida antes do resumo**, e essa ordem é o diagnóstico: remover uma entrada também quebra o resumo da seguinte, então um verificador que olhasse o hash primeiro reportaria toda remoção como alteração — da linha inocente depois da lacuna, mandando quem investiga para uma linha que ninguém tocou.

Entradas escritas antes da corrente existir continuam legíveis e são reportadas como **não cobertas**, nunca contadas como limpas. Um arquivo sem nenhuma entrada encadeada é reportado como `no chained entries: nothing here is covered` — nunca como íntegro, porque perder a corrente inteira é a primeira coisa que alguém tentaria.


:::info
**O que isso prova, e o que não prova.** Detecta uma trilha que foi **editada**, e diz onde. O que ele não faz é impedir alguém com acesso de escrita ao arquivo **e** a este algoritmo de reescrever a trilha inteira recalculando todos os resumos. Uma corrente que verifica prova que o arquivo não foi editado — não que é o mesmo arquivo. Compare o resumo do topo com a cópia no seu syslog remoto.

:::

# O que é recusado

**Log por fluxo não existe e não vai existir.** É precisamente o que o bloco de portas foi feito para evitar. Um CGNAT registrando cada fluxo gera volume que nenhum provedor consegue guardar por um ano de forma útil.

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a página que reúne este assunto
