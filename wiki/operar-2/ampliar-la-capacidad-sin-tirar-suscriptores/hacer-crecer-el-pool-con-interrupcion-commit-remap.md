# Hacer crecer el pool con interrupción: commit remap

Esta página trae el procedimiento para hacer crecer un pool existente, aceptando que todas sus sesiones caigan.


:::info
**En pocas palabras:** mida con `commit check`, programe una ventana, aplique con `commit remap` y confirme en un suscriptor real. Los CPE se reconectan solos en segundos, pero las conexiones largas se pierden.

:::

Acepte este camino cuando el pool es pequeño, la ventana está acordada, o no se puede organizar el [segundo pool](/s/wiki-es/doc/crecer-sin-interrupcion-un-segundo-pool-MtVBup2Qu1).


:::warning
Toda sesión del pool termina, no de forma ordenada, no tras un timeout, sino **en el instante del commit**.

:::

# Paso a paso


1. Ejecute `commit check` (o `commit`) y lea el conteo. Regístrelo en el ticket (vea [Medir antes: commit check](/s/wiki-es/doc/medir-antes-commit-check-eZxxMTaiA9)).
2. Elija una ventana y avise.
3. Aplique:

   ```
   commit remap
   ```
4. Confirme en el paquete, no en la configuración:

   ```
   show cgnat subscriber <dirección-que-usted-conoce>
   ```

   Verifique que tiene el bloque que prevé la nueva definición.

Los suscriptores se reconectan solos (un CPE reabre las sesiones en segundos), pero lo que era largo, como una VPN, una sesión SSH o una descarga, se perdió.

# En un equipo que forma par con otro


:::info
**En un equipo que forma par con otro** (una dirección de servicio en `vrrp`), cualquier cambio de mapeo hecho en uno solo de ellos deja a los dos mapeando a los suscriptores de forma diferente, y el `commit` también rechaza por eso hasta recibir `commit diverge`. Es lo esperado: los dos equipos no reciben el `commit` en el mismo instante. Haga el mismo cambio en el otro enseguida y verifique con `show cgnat ha`; el procedimiento está en [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49).

:::

# Cómo saber si salió bien

* `show cgnat subscriber <dirección-que-usted-conoce>` muestra el bloque que prevé la nueva definición.
* `show cgnat pool` muestra la definición nueva.
* `show cgnat history` registra el cambio con el operador que lo hizo.

# Próximo paso

[Crecer sin interrupción: un segundo pool](/s/wiki-es/doc/crecer-sin-interrupcion-un-segundo-pool-MtVBup2Qu1)
