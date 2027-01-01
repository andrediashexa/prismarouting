# O formato do registro, as falhas e a verificação da trilha

Esta página descreve o formato de cada registro de conexão exportado e por que o registro de liberação é obrigatório. As falhas (parada, queda) e a verificação da trilha estão nas páginas-filhas. Faz parte de [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).


:::info
**Em poucas palavras:** cada registro segue a RFC 8158 e diz quando, qual evento (16 alocado, 17 liberado, 12 portas esgotadas), qual assinante, qual endereço público e qual faixa de portas. Sem o registro de liberação, uma consulta pode apontar um assinante inocente.

:::

# O formato do registro (RFC 8158)

Cada registro exportado tem estes campos. **IE** (*Information Element*) é o número que identifica cada campo no IPFIX.

| IE  | Nome | Bits | Obrigatório | Conteúdo |
|----:|------|-----:|-------------|----------|
| 323 | `observationTimeMilliseconds` | 64   | sim         | instante do evento, em UTC |
| 230 | `natEvent` | 8    | sim         | 16, 17 ou 12 |
| 8   | `sourceIPv4Address` | 32   | sim         | endereço do assinante |
| 225 | `postNATSourceIPv4Address` | 32   | sim         | endereço público atribuído |
| 361 | `portRangeStart` | 16   | sim         | início do bloco |
| 362 | `portRangeEnd` | 16   | não         | fim do bloco |
| 283 | `natPoolId` | 32   | não         | índice do pool |

Os três valores de `natEvent` usados:

| Valor | Evento |
|------:|--------|
| **16** | bloco alocado (inclui extensão) |
| **17** | bloco liberado |
| **12** | portas esgotadas (um por assinante a cada 10 segundos) |

Há também um **segundo template**, com dois campos, que carrega o marcador de reinício (explicado em [Quando a caixa para ou cai](/s/wiki/doc/quando-a-caixa-para-ou-cai-jy79hlsmGZ)):

| IE  | Nome | Bits | Conteúdo |
|----:|------|-----:|----------|
| 323 | `observationTimeMilliseconds` | 64   | instante em que o marcador foi escrito |
| 160 | `systemInitTimeMilliseconds` | 64   | instante em que esta encarnação do dataplane começou |


:::warning
**Registros coletados por TCP em versões até a 0.34.0 têm o campo de hora errado.** Eles carregavam segundos desde o boot do dataplane em vez da hora do dia: o coletor decodificava uma alocação como `00:00:05`. O exportador UDP, carregando os mesmos eventos, decodificava a hora certa.

Três consequências, e a terceira é a que importa para guarda legal:

* registros de boots diferentes **não são ordenáveis**, porque o relógio volta a zero a cada reinício e o log anda para trás;
* os dois transportes não podiam se corroborar, que é a única razão de rodar os dois;
* **um pedido que nomeia uma hora do dia (que é todo pedido que este log existe para responder) não podia ser resolvido.**

Corrigido na **0.35.0**. Um log já coletado por TCP pode ser reparado se a hora de boot da caixa for conhecida; **nada recupera a ordenação entre reinícios**. Se você opera modo BPA e coletou por TCP em versão anterior, trate isso como um problema de retenção, não de cosmética.

:::

## Assinante de um pool NAT64

Assinante de um [pool NAT64](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) tem um template próprio, porque o IPFIX não tem campo que seja "um endereço IPv4 ou IPv6". É a mesma tabela com o endereço IPv6 no lugar do IPv4, como manda a seção 4.6.10 da RFC 8158, mais o tamanho do prefixo. A RFC não lista esse campo, mas esta caixa precisa dele: o assinante é o prefixo delegado, e só o endereço nomearia um /128 dele.

| IE  | Nome | Bits | Conteúdo |
|----:|------|-----:|----------|
| 27  | `sourceIPv6Address` | 128  | o prefixo delegado do assinante, endereço de rede |
| 29  | `sourceIPv6PrefixLength` | 8    | o tamanho dele, o `subscriber-length` do pool |

* Os outros campos são os mesmos e na mesma ordem.
* No syslog, o assinante sai como prefixo: `subscriber="2001:db8:1200:ab00::/56"`.
* Um pool NAT64 determinístico não registra bloco nenhum, como o IPv4. A trilha de configuração guarda o prefixo IPv6 interno, o `subscriber-length` e o `nat64-prefix`, e com eles a fórmula responde por qualquer instante.

# Por que a liberação é obrigatória

Este é o ponto mais fácil de perder, e ele muda a resposta jurídica. Observe no diagrama o intervalo entre a liberação e a nova alocação: nele, ninguém segura o bloco.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant C as Coletor
    P->>C: t0: bloco B alocado ao assinante X (natEvent 16)
    P->>C: t1: bloco B liberado por ociosidade (natEvent 17, obrigatório)
    Note over P,C: t1.5: ninguém segura o bloco B
    P->>C: t2: bloco B alocado ao assinante Y (natEvent 16)
```

Um juiz pergunta quem segurava (IP, porta em B) em **t1.5**. A consulta natural, *"a última alocação antes desse instante"*, responde **X**.


:::warning
Está errado: em t1.5 ninguém segurava aquele bloco. O provedor entregaria um assinante inocente.

Em t0.5 e t2.5 a mesma consulta acerta. O erro aparece **só na lacuna**, que é exatamente onde ninguém testa.

:::

Por isso o `natEvent 17` na liberação é correção, não capricho.

# O que é recusado

**Log por fluxo não existe e não vai existir.** É precisamente o que o bloco de portas foi feito para evitar. Um CGNAT registrando cada fluxo gera volume que nenhum provedor consegue guardar por um ano de forma útil.

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [Quando a caixa para ou cai](/s/wiki/doc/quando-a-caixa-para-ou-cai-jy79hlsmGZ) | as liberações na parada planejada, o transbordo, a queda de energia e o marcador de reinício |
| [Verificar que a trilha não foi adulterada](/s/wiki/doc/verificar-que-a-trilha-nao-foi-adulterada-AWtXrQS1QL) | `show cgnat history verify` e como ler cada resultado |

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a página que reúne este assunto
