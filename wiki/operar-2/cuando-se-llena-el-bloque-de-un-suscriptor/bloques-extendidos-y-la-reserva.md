# Bloques extendidos y la reserva

Esta página explica cómo dar un bloque de puertos más al suscriptor que llenó el suyo, y por qué un pool determinístico necesita una reserva para eso.


:::info
**En pocas palabras:** con `max-blocks` por encima de 1, quien llena su bloque recibe otro, hasta el tope. En un pool dinámico (BPA) esto funciona directamente. En un pool determinístico, solo con `reserve`, y activar la reserva tira todas las sesiones del pool.

:::

# Cómo funciona la extensión

Con `max-blocks` por encima de 1 (el máximo es 255), un suscriptor con todos los bloques llenos recibe **otro**. De dónde sale ese bloque depende del modo del pool:

* en un pool **dinámico** (BPA), de una lista de bloques libres. Entregar el segundo es la misma operación que entregar el primero;
* en un pool **determinístico** (cada suscriptor tiene el bloque calculado por una fórmula fija), solo de una **reserva** separada para eso con `reserve`. Sin reserva no existe bloque sobrante, y el suscriptor que se llena se descarta como antes.

```
configure
 nat
  cgnat
   pool residencial
    max-blocks 2
    exit
   exit
  exit
 commit
```

El diagrama muestra lo que decide el equipo cuando se llenan todos los bloques de un suscriptor. Observe que en el pool determinístico todo depende de que haya reserva.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A(["<b>Prisma</b><br/><small>bloques del suscriptor<br/>todos llenos</small>"])
    B{"¿Modo del pool?"}
    R{"¿Tiene reserve?"}
    C{"¿Todavía por debajo<br/>de max-blocks?"}
    E{"¿Hay bloque libre<br/>en el pool o en la reserva?"}
    G["Extiende<br/><small>registra natEvent 16</small>"]
    D["Descarta<br/><small>natEvent 12</small>"]
    A -- "verifica" --> B
    B -- "dinámico" --> C
    B -- "determinístico" --> R
    R -- "sí" --> C
    R -- "no: no hay bloque sobrante" --> D
    C -- "sí" --> E
    C -- "no: el tope es el tope" --> D
    E -- "sí" --> G
    E -- "no" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A prisma
```

El **tope** importa tanto como la extensión. Sin él, un host infectado consume el pool que necesitan todos los demás suscriptores, y usted cambia un reclamo de cliente por una caída general.

## El registro de la extensión

Cada extensión se registra como `natEvent 16`, y su liberación como `natEvent 17`. Una extensión no se puede deducir de nada, ni de la fórmula ni del primer bloque. Por eso, un bloque que el log no registra no se puede atribuir a nadie.

# La reserva de un pool determinístico

En un pool determinístico, la fórmula asigna **todos** los bloques a alguien. Un bloque entregado como extensión sin reserva sería un bloque que la fórmula le da a otra persona. Entregarlo rompería el mapeo de esa persona, sin error en ninguna parte.

`reserve <n>` resuelve esto: saca `n` bloques de **cada** dirección pública de la fórmula y los guarda para extensiones.


:::warning
**Activar o cambiar la reserva es un cambio de capacidad.** La fórmula pasa a tener menos bloques por dirección, el pool se reconstruye y **caen todas sus sesiones**. Por eso el `commit` común lo rechaza, y hay que pedirlo por su nombre con `commit remap`. Hágalo en una ventana de mantenimiento.

:::


1. Revise el impacto antes. Cuántos suscriptores pierden el bloque o cambian de lugar depende de la política del pool, y `commit check` da la cuenta exacta.
2. Configure la reserva y el tope, y confirme con `commit remap`:

   ```
   configure
    nat
     cgnat
      pool residencial
       reserve 1
       max-blocks 2
       exit
      exit
     exit
    commit remap
   ```
3. Revise la cuenta en `show cgnat pool`: cuántos bloques por dirección usa todavía la fórmula y cuántos quedaron guardados.


:::info
**El bloque de la reserva no sale de la fórmula, así que tiene que ir al log.** En un pool determinístico con reserva, cada bloque de extensión se exporta como `natEvent 16` y se libera como `natEvent 17`, exactamente como en un pool dinámico. Es lo único que un pool determinístico registra por suscriptor. Un pool con reserva y **sin exportación** configurada recibe un aviso en el `commit check` y en el `commit`: sin el registro, nadie puede decir de quién era un puerto de esa reserva.

:::

## Reserva pequeña y reserva agotada

* Una reserva **menor que el número de workers** del dataplane se acepta, con aviso. Los workers que quedaron sin bloque reservado no pueden extender a sus suscriptores.
* La **reserva agotada** se cuenta aparte en `show cgnat blocks`, separada del suscriptor que llegó a `max-blocks`. La primera pide una reserva mayor; la segunda, un tope mayor.

# Cómo saber si salió bien

* `show cgnat pool` muestra los bloques guardados en la reserva.
* `show cgnat subscriber <ip>` muestra el bloque de extensión marcado como tal, para quien llenó el primero.
* El colector de logs recibe `natEvent 16` en cada extensión.

# Próximo paso

[Empezar pequeño y hacer crecer solo a quien lo necesita](/s/wiki-es/doc/empezar-pequeno-y-hacer-crecer-solo-a-quien-lo-necesita-iwNsOwMBWf)
