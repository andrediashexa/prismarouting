# Registros: cuando el colector desaparece

Esta página explica qué hace el equipo con los registros cuando el colector se cae. En los transportes TCP, un colector caído no cuesta registros mientras haya dónde escribir.


:::info
**En pocas palabras:** el equipo retiene en memoria, después en disco, intenta reconectar cada 5 s y, cuando el colector vuelve, reenvía todo en orden. Solo hay pérdida cuando se llena el disco reservado.

:::

# La secuencia

Observe el orden del reenvío: lo atrasado sale antes que lo nuevo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant D as Dataplane
    participant E as Exportador TCP
    participant V as Volumen de log
    participant C as Colector
    D->>E: Eventos de bloque
    E-xC: La conexión se cae
    E->>E: Guarda en memoria
    E->>V: Pasó de 1 MB pendiente, graba en disco
    E-->>C: Intenta de nuevo cada 5 s
    C->>E: La conexión vuelve
    E->>C: Primero el template, después el desborde
    E->>C: Solo entonces lo que vino después
```

# Las cuatro etapas


1. **Cola.** El dataplane pone cada evento en una cola por núcleo de trabajo, con un tope de 8192 eventos. El contenedor de log los lee de una cola propia, con un tope de 65536. Si el exportador se atrasa más allá de eso, el excedente se descarta y se cuenta, nunca se acumula sin límite.
2. **Desborde.** Con el colector caído, lo que el socket no aceptó queda en memoria hasta pasar de 1 MB. A partir de ahí va a un archivo en el volumen de log, uno por transporte:
   * `/var/log/prisma-routing/ipfix-spill.bin`
   * `/var/log/prisma-routing/syslog-spill.bin`

   Un colector conectado y lento no pierde la conexión: lo que espera va al archivo cuando pasa 10 segundos sin aceptar nada, o cuando pasa de 8 MB. **Cada archivo se detiene en un tope: en el volumen de log, su parte del volumen; fuera de él, 256 MB.**
3. **Reenvío.** Al reconectar, el archivo vuelve **antes** que cualquier registro nuevo, un trozo a la vez, porque una asignación tiene que llegar al colector antes que su liberación. Cada registro mantiene la marca del instante en que ocurrió el evento, no la de la entrega.
4. **Descarte.** Solo ocurre cuando no hay dónde escribir (el archivo en el tope, el volumen lleno, o el archivo imposible de abrir), y se cuenta. Al detenerse el equipo, cuando el contador muere junto con el proceso, la pérdida se escribe en el registro del sistema.

# El límite honesto del TCP

Los bytes que el socket aceptó cuentan como enviados. Los pocos registros escritos en el instante en que se cae la conexión pueden perderse. El IPFIX sobre TCP no tiene confirmación de recepción.

Es mucho mejor que el UDP, pero no es absoluto. Por eso los contadores quedan a la vista.

# Próximo paso

[Registros: dimensionar el volumen de log](/s/wiki-es/doc/registros-dimensionar-el-volumen-de-log-7qrGgwEaia)
