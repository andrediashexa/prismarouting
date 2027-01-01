# Medir antes: commit check

Esta página muestra cómo saber, antes de aplicar, cuántos suscriptores de un pool determinístico va a mover un cambio.


:::info
**En pocas palabras:** `commit check` hace la cuenta exacta sin tocar el equipo. El `commit` común rechaza el cambio mostrando la misma cuenta. El primer número de la cuenta es la cantidad de clientes que van a llamar: regístrelo en el ticket.

:::

# Medir


1. Haga el cambio y, en lugar de `commit`, ejecute `commit check`:

   ```
   configure
    nat
     cgnat
      pool residencial
       prefix-outside 45.170.16.0/26
       exit
      exit
     exit
    commit check
   ```
2. Lea el resultado. El `commit check` mide sin tocar el equipo: advierte que el cambio remapea suscriptores, imprime la cuenta y hasta dos suscriptores de ejemplo, y recuerda que el `commit` va a rechazar.

El `commit` común imprime la misma cuenta al **rechazar** el cambio, y solo lo aplica cuando se pide por su nombre. Los dos funcionan también desde dentro del bloque del pool, sin necesidad de salir de él.

# La cuenta no es una estimación

El dataplane retiene las dos definiciones y ejecuta la misma aritmética que ejecutaría después. Responde:

* cuántos suscriptores se mueven;
* cuántos tienen estado vivo en ese instante;
* adónde van dos de ellos.

Un suscriptor al que la definición nueva ya no atiende cuenta como movido. El ejemplo dice que pasa a ser atendido por ningún bloque: es la misma interrupción para el cliente y peor para usted, porque nada lo va a registrar.

# El rechazo del commit

Con el `commit` común, el rechazo es este:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 61 hold live
    state right now
    100.64.0.0 moves from 200.150.0.16:1024-1535 to 45.170.16.0:1024-1535
    100.64.0.1 moves from 200.150.0.17:1024-1535 to 45.170.16.1:1024-1535
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```


:::info
La diferencia entre un operador que escucha *"esto cambia el mapeo"* y uno que lee la línea de arriba es saber lo que está a punto de hacer.

Registre ese primer número en el ticket de cambio: **es la cantidad de clientes que van a llamar.**

:::

# Próximo paso

[Pool dinámico: la capacidad es por worker](/s/wiki-es/doc/pool-dinamico-la-capacidad-es-por-worker-XhPJWT63Sc)
