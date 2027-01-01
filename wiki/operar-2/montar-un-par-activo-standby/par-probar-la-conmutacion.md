# Par: probar la conmutación

Haga esta prueba en una ventana de mantenimiento, antes de necesitar el par. Demuestra que el equipo de reserva asume y que el suscriptor vuelve a navegar.


:::warning
**Cada conmutación corta las conexiones en curso**, y la vuelta (por el `preempt`) las corta de nuevo. Hágala en una ventana.

:::

# Paso a paso


1. **Verifique el punto de partida.** En los dos equipos, `show cgnat ha`: A en `master, holding the address`, B en `backup`, el par emparejado y los pools iguales.
2. **Anote la dirección pública y el bloque de un suscriptor de prueba** en el equipo A:

   ```
   show cgnat subscriber <ip do assinante>
   ```
3. **Provoque la falla en el equipo A.** Una a la vez, y con tiempo para volver entre ellas:
   * **desconecte el cable del upstream** (`enp2s0`): prueba el `track`. El equipo A debe anunciar 50 y perder ante el B;
   * **baje la prioridad** desde la VTY (`vrrp 1 priority 50` y `vrrp 2 priority 50`, `commit`): prueba la elección;
   * **apague el equipo A**: prueba la pérdida del equipo completo.
4. **Verifique el equipo B.** `show cgnat ha` debe mostrar `master, holding the address`, y el suscriptor debe volver a navegar en algunos segundos. Verifique `show cgnat subscriber` en el B:
   * en un pool determinístico, la misma dirección pública y el mismo bloque;
   * en un pool BPA, un bloque nuevo.
5. **Deshaga la falla.** Con el `preempt`, el equipo A retoma el servicio. Verifique de nuevo en los dos.


:::info
**Detectar el cable desconectado depende de que la placa informe la caída del enlace al dataplane.** Verifíquelo en su placa: con el cable desconectado, `show cgnat ha` en el equipo A debe mostrar la prioridad anunciada menor que la configurada.

:::

# Cómo saber si salió bien

| Lo que usted ve | Qué quiere decir | Qué hacer |
|-----------------|------------------|-----------|
| B pasa a `master, holding the address` y el suscriptor vuelve en algunos segundos | la conmutación funciona | siga con la próxima falla |
| con el cable desconectado, la prioridad anunciada de A sigue igual a la configurada | la placa no informa la caída del enlace al dataplane | el `track` no va a funcionar por cable en esa placa |
| en un pool determinístico, el suscriptor vuelve con otra dirección o bloque | los pools divergen entre los equipos | iguale los pools y copie el `peer.conf` de nuevo |

# Ver también

* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc)
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49)
