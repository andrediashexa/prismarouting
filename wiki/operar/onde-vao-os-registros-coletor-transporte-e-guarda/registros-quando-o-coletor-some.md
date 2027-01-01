# Registros: quando o coletor some

Esta página explica o que a caixa faz com os registros quando o coletor sai do ar. Nos transportes TCP, um coletor fora do ar não custa registro enquanto houver onde escrever.


:::info
**Em poucas palavras:** a caixa segura em memória, depois em disco, tenta reconectar a cada 5 s e, quando o coletor volta, reenvia tudo na ordem. Só há perda quando o disco reservado enche.

:::

# A sequência

Observe a ordem do reenvio: o atrasado sai antes do novo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant D as Dataplane
    participant E as Exportador TCP
    participant V as Volume de log
    participant C as Coletor
    D->>E: Eventos de bloco
    E-xC: A conexão cai
    E->>E: Guarda em memória
    E->>V: Passou de 1 MB pendente, grava em disco
    E-->>C: Tenta de novo a cada 5 s
    C->>E: A conexão volta
    E->>C: Primeiro o template, depois o transbordo
    E->>C: Só então o que veio depois
```

# As quatro etapas


1. **Fila.** O dataplane põe cada evento numa fila por núcleo de trabalho, com teto de 8192 eventos. O contêiner de log os lê de uma fila própria, com teto de 65536. Se o exportador fica para trás além disso, o excedente é descartado e contado, nunca acumulado sem limite.
2. **Transbordo.** Com o coletor fora do ar, o que o socket não aceitou fica em memória até passar de 1 MB. Daí em diante vai para um arquivo no volume de log, um por transporte:
   * `/var/log/prisma-routing/ipfix-spill.bin`
   * `/var/log/prisma-routing/syslog-spill.bin`

   Um coletor conectado e lento não perde a conexão: o que espera vai para o arquivo quando ele passa 10 segundos sem aceitar nada, ou quando passa de 8 MB. **Cada arquivo para num teto: no volume de log, a parte dele no volume; fora dele, 256 MB.**
3. **Reenvio.** Na reconexão, o arquivo volta **antes** de qualquer registro novo, um pedaço de cada vez, porque uma alocação tem de chegar ao coletor antes da sua liberação. Cada registro mantém o carimbo do instante em que o evento aconteceu, não o da entrega.
4. **Descarte.** Só acontece quando não há onde escrever (o arquivo no teto, o volume cheio, ou o arquivo impossível de abrir), e é contado. Na parada da caixa, quando o contador morre junto com o processo, a perda é escrita no registro do sistema.

# O limite honesto do TCP

Bytes que o socket aceitou contam como enviados. Os poucos registros escritos no instante em que a conexão cai podem se perder. O IPFIX sobre TCP não tem confirmação de recebimento.

É muito melhor que o UDP, mas não é absoluto. Por isso os contadores ficam à vista.

# Próximo passo

[Registros: dimensionar o volume de log](/s/wiki/doc/registros-dimensionar-o-volume-de-log-zv1hql3UZo)
