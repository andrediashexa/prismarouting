# Modo BPA: IPFIX por bloco, o nome do assinante e o syslog

O IPFIX por bloco do modo BPA, como dar nome ao assinante no registro e o que fazer se o coletor só fala syslog. Esta página faz parte de [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).

# Modo BPA: IPFIX por bloco

Um registro por **alocação de bloco** (RFC 8158) — não por fluxo. É a diferença entre alguns registros por assinante por dia e um por conexão.

Três transportes, que podem ficar ligados ao mesmo tempo:

| Transporte | Por onde sai | Quando usar |
|------------|--------------|-------------|
| IPFIX sobre UDP | pelo contêiner de log da caixa, de um socket no endereço `src`; pelo próprio dataplane quando o exportador está numa VRF, quando o contêiner não consegue usar esse endereço ou quando ele não está no ar | telemetria. Perde registro sob congestionamento, sem aviso |
| IPFIX sobre TCP | pelo Linux da caixa (o contêiner de log; o próprio dataplane, se o contêiner não estiver no ar), com transbordo em disco se o coletor cair | **guarda legal**. Carrega a identidade do assinante, como o syslog; o UDP não |
| syslog (RFC 5424 sobre TCP) | pelo Linux, com o mesmo transbordo | o coletor que só lê syslog, que é a maioria |


:::warning
**Um pool BPA sem nenhuma exportação é um pool que não consegue responder a um ofício.** Em modo BPA o registro exportado é a única prova de quem segurava uma porta pública. `commit check` e `commit` avisam, nomeando o pool, quando um pool BPA — ou determinístico com `reserve` — vai ficar numa caixa em que nada exporta: nem UDP ligado com coletor, nem coletor TCP, nem syslog. É aviso e não recusa, porque um pool montado antes do coletor existir é uma configuração correta; mas não o deixe carregando assinantes assim.

:::

## Configurando

A exportação por UDP precisa saber **para onde** ir antes de ser ligada. São dois comandos, nesta ordem:

```
configure
 nat
  cgnat
   logging udp <coletor> src <origem> [port <n>]   destino do UDP
   logging enable                                  liga a exportação UDP
   exit
  exit
 commit
```

`src` é o endereço de origem dos pacotes IPFIX e **não é opcional**: sem ele a caixa recusa. Use um endereço que o coletor reconheça como sendo desta caixa — normalmente o de gerência. Sem `port`, vale 4739, a porta registrada pelo RFC 7011.

Os demais comandos, todos dentro de `nat` > `cgnat`:

| Comando | O que faz |
|---------|-----------|
| `logging tcp <coletor> [port <n>]` | exportação por TCP |
| `logging tcp disable` | desliga o transporte TCP |
| `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta os mesmos eventos como linhas syslog (RFC 5424) |
| `logging syslog disable` | desliga o transporte syslog |
| `logging udp disable` | apaga o destino UDP |
| `logging disable` | desliga a exportação UDP |

O destino UDP volta em `show running-config`, sobrevive a `save`, a `rollback` e ao boot — e é reaplicado na ordem certa, o destino antes do estado.

### Se você ligar a exportação sem dizer para onde

`commit check` recusa antes de aplicar qualquer coisa:

```
error: cgnat logging enable: UDP export has no collector
    nothing would leave this box; add 'logging udp <collector> src <source>'
    beside it under 'nat' / 'cgnat', or export over TCP with 'logging tcp
    <collector>'
    the dataplane refuses the statement, and it would refuse it half way
    through this commit
```

`logging tcp` **não** satisfaz esse requisito: os dois transportes são caminhos independentes, e `logging enable` liga o de UDP.

A recusa vale quando é **esta mudança** que cria o problema. Numa caixa que já está nesse estado — exportação ligada e o destino apagado por baixo dela — a mesma frase sai como `warning:` e o commit passa, porque senão a única configuração que a caixa não conseguiria aplicar seria justamente a que conserta isso.


:::warning
**Em versões até a 0.63.0 a exportação por UDP não funcionava em nenhuma appliance instalada.** Não havia comando na VTY que dissesse para qual coletor enviar, então o dataplane recusava `logging enable` — e, até a 0.63.0, o `commit` respondia `commit complete` por cima dessa recusa. Uma operação que acreditava estar guardando registros de retenção legal não estava guardando nada.

Se você opera modo BPA (chamado `dynamic` até a 0.151.0) e ligou a exportação por UDP em versão anterior, trate isso como uma lacuna de retenção no período: os registros daquele intervalo não existem. A exportação por TCP nunca foi afetada.

:::

### Conferindo que está mesmo exportando

```
show cgnat logging       estado da exportação e para onde ela vai
```

Uma linha `exporter` com endereço é a prova de que existe destino; `exporter none` significa que nada sai por UDP, **mesmo com o estado** `**enabled**` — apagar o destino não desliga a exportação, só a deixa sem para onde ir.

A mesma tela tem uma parte para o transporte TCP e outra para o syslog. Cada uma diz o coletor e se está `connected`, `connecting` ou `disconnected`, quanto já foi enviado e quanto está pendente, e a linha `spill`: bytes no disco, quantos já voltaram ao coletor e quantos foram descartados. Um transporte desligado aparece como `disabled`.

Acima das duas, uma linha diz quem carrega os fluxos TCP: `TCP streams carried by the log container`, o contêiner de log da caixa, ou `TCP streams carried by the dataplane` quando ele não está no ar. Na parte do UDP, a linha `sender` diz o mesmo para o IPFIX sobre UDP e, quando é o dataplane, por quê. E a linha `file` de cada transporte diz quantos bytes o arquivo de transbordo tem agora, o teto dele e quanto o teto já recusou; a linha `ceiling` embaixo dela diz de onde veio o teto — o volume de log, o que fica reservado e quantos transportes o dividem, ou os 256 MB fixos — e quantos dias de coletor fora do ar ele aguenta a 200 mil assinantes.

O autoteste de boot também confere isso, e compara duas coisas diferentes: o que a caixa foi mandada fazer e o que o dataplane realmente tem. Se a configuração pede exportação e o dataplane está sem ela, o boot falha e diz qual das duas metades não pegou — porque uma configuração recusada é indistinguível de uma que está funcionando quando se olha só para o arquivo.

```
show cgnat logging       estado da exportação
show cgnat blocks        blocos atualmente alocados (e quantos estão presos)
```

Os blocos em uso agora; os registros já exportados estão no coletor.

### Vendo os registros ao vivo

`show cgnat logging` mostra contadores. Para ver os próprios registros que a caixa está exportando, um por linha, enquanto acontecem:

```
monitor cgnat logging
```

```
monitor cgnat logging   Ctrl-C to stop
  each block event as the dataplane exports it, at the time its record carries.
  Whether an event reached a collector is not known one by one: the '--' lines
  say what each stream sent.
21:26:05 BOOT      this dataplane has been up since 2026-10-02 21:26:01
21:26:10 ALLOC     100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:10 EXHAUSTED 100.64.0.12     no free block in pool din
21:26:12 RELEASE   100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:15 -- ipfix-udp 10.0.0.2:4739  by the dataplane:  +7 sent
21:26:15 -- +30 exhaustion repeats held back
```

Cada linha é um evento de bloco: `ALLOC` (o assinante recebeu o bloco), `RELEASE` (devolveu), `EXHAUSTED` (pediu e não havia bloco livre; um por assinante a cada 10 segundos, não um por pacote recusado), com o IP do assinante, o IP público, a faixa de portas e o pool pelo nome. A hora é a mesma que vai no registro. Quando a caixa conhece a identidade do assinante (login PPPoE ou DHCP), ela aparece logo abaixo.

As linhas `--` saem a cada 10 segundos, só quando algo mudou, e dizem por transporte quanto foi enviado, quanto está esperando e quanto se perdeu. A tela não sabe se **um** registro específico chegou ao coletor — a exportação conta por transporte, não por registro — e diz isso no cabeçalho.

Filtros, que podem ser combinados:

```
monitor cgnat logging subscriber 100.64.0.5      só esse assinante
monitor cgnat logging public 200.150.0.16:2000   só quem usa essa porta pública
monitor cgnat logging event release              só um tipo de evento
monitor cgnat logging pool din                   só esse pool
monitor cgnat logging seconds 60                 para sozinho depois de 60 s
monitor cgnat logging raw                        a forma de fio
```

Com `raw`, cada evento sai como o registro IPFIX campo a campo (323 hora, 230 tipo do evento, 8 assinante, 225 IP público, 361/362 portas, 283 pool, 371 identidade) e, se o syslog estiver configurado, a linha RFC 5424 exatamente como o coletor a recebe.

O monitor só lê: não para, não atrasa e não tira nada da exportação. Se ele ficar para trás (um terminal lento, por exemplo), diz quantas linhas não mostrou.

## Bloco preso por encaminhamento de porta também é evento

Um [encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) num pool BPA prende o bloco do assinante enquanto o forward existir. Prender gera uma **alocação** e soltar gera uma **liberação**, como qualquer outro bloco: em modo BPA o log é o único registro de quem segurou um bloco, e um bloco segurado sem registro é um mapeamento que ninguém consegue atribuir depois.

Um segundo forward dentro de um bloco que já está preso **não** gera outro registro — o evento é do bloco, não do forward. Duas alocações do mesmo bloco sem uma liberação entre elas é exatamente a lacuna que faz uma consulta futura responder errado.

## Por que TCP existe

Com UDP, a pergunta *"o coletor recebeu?"* não tem resposta — e a pergunta que realmente importa é **"o que acontece quando o coletor cai?"**. Com UDP, a resposta é silêncio: registros de retenção legal desaparecem sem que nada indique.

É exatamente esse o caso que o produto verifica: derrubar o coletor e conferir o que acontece com os registros.

# Dar nome ao assinante no registro

Uma ordem judicial nomeia uma pessoa. O registro nomeia um endereço privado num instante. Juntar os dois exigia um segundo sistema e um passo manual, feito sob pressão por quem está de plantão — que é exatamente a condição em que se manda a resposta errada.

A caixa passa a carregar a identidade no próprio registro:

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

O arquivo é um assinante por linha, escrito pelo seu sistema de provisionamento:

```
# comentários e linhas em branco são ignorados
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

**Ou direto do arquivo de lease do seu DHCP**, se você roda IPoE e já tem a resposta:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

A gramática é a do ISC dhcpd. A identidade é o `client-hostname` quando o lease tem um, e o endereço `hardware ethernet` quando não tem — o primeiro é o que o suporte reconhece, o segundo é o que sempre existe. Lease sem nenhum dos dois não vira entrada, e aquele endereço fica `unknown` em vez de ganhar algo inventado.

**Só lease** `**active**` **conta.** O arquivo guarda todo lease que o servidor já escreveu, e um `free` ainda carrega o nome do último cliente — nomear um assinante a partir de um desses é dar a resposta errada a uma ordem judicial com cara de certa. Endereço renovado aparece várias vezes e **vence o último**, que é o contrário da regra do mapa estático; por isso são dois comandos e não um que adivinha pelo começo do arquivo.

**O arquivo é lido inteiro ou recusado inteiro.** Uma linha que não é comentário nem `<endereço> <identidade>` é recusada dizendo qual linha, e a tabela em vigor não muda — um provisionamento que escreveu uma linha torta pode ter escrito outra, e uma tabela faltando um assinante em silêncio é justamente a falha que isso existe para evitar. Endereço repetido também é recusado: duas identidades para um endereço são duas respostas para a pergunta que o juiz faz, e escolher uma seria a caixa decidindo qual assinante nomear. Um nome com mais de 31 caracteres é levado em parte, e o `show cgnat identity` conta quantos foram cortados: o assinante existe, e um nome parcial é melhor que registro nenhum.

**Ou da contabilidade que o seu BNG já manda**, se a autenticação é PPPoE e a resposta já existe num RADIUS:

```
nat
 cgnat
  identity radius secret <segredo compartilhado> [port <n>]
  identity radius disable
  exit
 exit
```

Sem `port`, a caixa escuta na 1813, a porta de contabilidade do RADIUS. `identity radius disable` fecha o listener.

Aqui a caixa não é o servidor RADIUS: ela não autentica ninguém e não responde Access-Request. Ela é um segundo destino da contabilidade, lendo dela uma coisa só — qual assinante está em qual endereço. Um `Start` ou um `Interim` que traz endereço e nome diz quem está ali, um `Stop` tira o nome, e um `Interim` sem endereço não muda nada, porque adivinhar de qual endereço ele falava é exatamente como um assinante acaba nomeado no registro de outro.

**O segredo é obrigatório e conferido em todo pacote**, e pacote que não bate é descartado sem resposta. Sem essa conferência, qualquer um que alcance a porta nomearia qualquer assinante em qualquer endereço, e o log de compliance passaria a aceitar ditado. As duas recusas são contadas separadas — autenticador ruim é a caixa de outro (ou o segredo desta errado), pacote malformado é cliente quebrado de alguém:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**O segredo não volta em nenhuma tela.** O `show configuration` imprime `secret <set, not shown>`, e o arquivo salvo guarda o valor de verdade — a caixa precisa subir o próprio listener depois de um reboot. É o mesmo tratamento que a community SNMP já tem.

**A identidade é tomada no instante da alocação**, não na hora em que o registro sai. Entre uma coisa e outra o lease pode ter mudado de dono, e um registro nomeando quem tem o endereço depois é um registro bem formado, guardado, e errado.

**E a liberação repete o nome que a alocação disse.** O bloco guarda o nome com que foi anunciado, e o registro de liberação lê esse nome de volta, mesmo que a tabela tenha mudado no meio - um lease que trocou de dono, um `Stop` do RADIUS, um mapa reescrito. Assim qualquer um dos dois registros responde sozinho a um ofício, e o que ele diz sobre o mês passado é o que era verdade no mês passado. Quando não há nome guardado - um assinante que a tabela nunca teve -, a liberação consulta a tabela em vigor naquele instante.

**Endereço que a caixa não conhece vira** `**unknown**`**, e o registro sai assim mesmo.** Registro faltando é pior que registro incompleto, e o coletor precisa distinguir "a caixa não sabe" de "a caixa não disse".

**É dado pessoal, e nada imprime uma entrada.** O `show cgnat identity` diz quantas entradas existem e quando o arquivo foi lido - e, numa caixa sem tabela, que todo registro vai dizer `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

Nenhuma outra tela desta caixa carrega identidade. A presença dela no log é a razão pela qual o log é protegido.

**Nos dois transportes que a carregam:** no syslog ela vai como `subscriberId` dentro do dado estruturado; no IPFIX sobre TCP vai como elemento **371** `**userName**`. O id do template do registro de bloco passou de 256 para 258 por causa disso — o IPFIX não permite que um id signifique dois conjuntos de campos, e um coletor com o 256 em cache leria os primeiros bytes da identidade como id de pool. Se o seu coletor guarda templates, ele vai simplesmente esperar o novo, que a caixa reenvia a cada minuto.

O exportador **UDP** não mudou: ele continua com os sete campos da RFC 8158 e sem identidade.

**Assinante só IPv6, de um** [**pool NAT64**](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd)**:** quem o nomeia é o `Delegated-IPv6-Prefix` (atributo 123 da RFC 4818), o prefixo que o BNG delegou. O registro leva o nome da delegação que **cobre** o prefixo do assinante: um /56 delegado a cada cliente de um pool cortado em /56, ou um /48 que cobre todos os /56 de uma empresa. Uma delegação mais longa que o assinante — um /60 dentro de um /56 — cobre só parte dele, e o registro diz `unknown`. Uma delegação nova substitui qualquer outra que ela sobreponha: o prefixo delegado agora é daquele cliente, e a entrada antiga é um `Stop` que não chegou.

**Quando a própria caixa é o BNG** (PPPoE), quem segurava cada endereço interno é ela mesma que registra: o histórico de sessões, `show pppoe history`, escrito no início e no fim de cada sessão, com ou sem resposta do RADIUS, encadeado por hashes como a trilha de configuração e guardado no mesmo volume de log. O endereço interno e o instante de um registro de bloco levam ao assinante com `show pppoe history address <endereço> at <hora>`; veja [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).

**A contabilidade é lida a cada segundo, com ou sem exportação ligada.** Antes ela só era lida depois que o primeiro template IPFIX saía — até um intervalo de template depois do `logging enable` —, e todo bloco alocado nesse meio-tempo saía `unknown` mesmo com o BNG já tendo dito quem era.

# Quando o seu coletor só fala syslog

A maioria dos coletores de ISP lê syslog e mais nada. Os mesmos eventos saem como linhas **RFC 5424**, sem mudar o que é registrado: um registro por alocação e por liberação, nunca por fluxo.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

Uma linha de alocação chega assim:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(quebrada aqui em três linhas para caber na página; chega como uma linha só.)

O campo que vem depois de `prisma-cgnat -` diz o que é a linha, e é por ele que se filtra:

| Nome | Evento |
|------|--------|
| `BLOCK-ALLOC` | bloco alocado (`natEvent` 16) |
| `BLOCK-RELEASE` | bloco liberado (`natEvent` 17); a frase no fim diz `released` no lugar da seta |
| `PORTS-EXHAUSTED` | portas esgotadas (`natEvent` 12) |
| `BOOT-MARKER` | o marcador de reinício, com o instante em que esta encarnação do dataplane começou |

`subscriberId` vem sempre: com o nome da tabela de identidade, ou `unknown` quando a caixa não sabe quem estava no endereço.

**O horário é o mesmo do registro IPFIX, com a mesma precisão de milissegundo, em UTC.** É isso que permite colocar os dois lado a lado: um log cujo relógio não pode ser comparado com o outro não corrobora nada — e corroborar é a razão de existir um segundo transporte.

**O número de empresa é seu, e não tem padrão.** A RFC 5424 reserva um nome de dado estruturado sem sufixo `@empresa` para nomes registrados na IANA, e este produto não tem um. Inventar um colocaria, no log de todo operador, um nome que amanhã significa outra coisa para quem o registrar. Então a caixa **recusa** o comando sem `enterprise <n>` — no prompt, onde dá para resolver, e não em um ano de linhas que o coletor interpretou errado.

O transporte é TCP, com enquadramento por contagem de octetos (RFC 6587): o tamanho e um espaço antes de cada linha. A porta padrão é 601. Vale o mesmo que vale para o IPFIX sobre TCP — se o coletor cair, os bytes vão para um arquivo de transbordo na própria caixa e voltam na reconexão, na ordem. Cada transporte tem o arquivo dele.

Os dois podem ficar ligados ao mesmo tempo: o coletor do provedor lendo syslog e outro lendo IPFIX. `logging syslog disable` desliga só o syslog.

| Você digitou | A caixa diz |
|--------------|-------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, com o porquê |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listando as que são |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a página que reúne este assunto
