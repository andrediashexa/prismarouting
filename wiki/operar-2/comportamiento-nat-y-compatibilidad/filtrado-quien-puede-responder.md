# Filtrado: quién puede responder

Esta página explica los dos modos de **filtrado** de un pool: quién, en internet, puede enviar paquetes a un puerto que el suscriptor abrió.


:::info
**En pocas palabras:** el predeterminado, `endpoint-independent`, deja que cualquiera responda y mantiene funcionando los juegos y el peer-to-peer. `address-dependent` solo acepta a quien el suscriptor contactó: reduce el tráfico no solicitado, pero rompe parte de esas aplicaciones. El cambio no tira sesiones.

:::

# Los dos modos

| Modo | Quién alcanza un mapeo abierto | Costo |
|------|--------------------------------|-------|
| `filter endpoint-independent` (predeterminado) | cualquiera                     | el tráfico no solicitado llega al suscriptor |
| `filter address-dependent` | solo el remoto que el suscriptor contactó | algunas aplicaciones peer-to-peer dejan de funcionar |


:::info
La elección es suya, no del producto. `address-dependent` reduce los barridos y el tráfico no solicitado que llega al suscriptor; a cambio, rompe parte del peer-to-peer y de los juegos que dependen de una conexión que viene de un tercero. `endpoint-independent` es el predeterminado porque es lo que mantiene funcionando esas aplicaciones.

:::

# Cambiar el modo


1. Entre en el pool y elija el modo:

   ```
   configure
    nat
     cgnat
      pool residencial
       filter address-dependent
       exit
      exit
     exit
    commit
   ```
2. Listo: es un ajuste **aplicado sin reconstruir** y no tira sesiones.

# El reenvío de puertos queda afuera

Un [reenvío de puertos](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) queda **fuera** de este filtrado. `address-dependent` pregunta "¿el suscriptor habló con usted antes?", y en un reenvío la respuesta es no, por definición. Si entrara en el filtro, el puerto abierto funcionaría solo para aquel a quien el suscriptor respondió por última vez.

# El filtrado no cambia el mapeo

La verificación **no** entra en la clave de búsqueda de la sesión, a propósito. Poner la dirección remota en la clave le daría al suscriptor un puerto externo diferente por destino (mapeo *dependiente* del destino). Eso rompería exactamente las aplicaciones peer-to-peer que este producto existe para mantener funcionando.

Filtrado y mapeo son decisiones separadas, y aquí solo cambia la primera.

# Cómo saber si salió bien

Después de cambiar a `address-dependent`, un paquete que viene de un host que el suscriptor nunca contactó pasa a descartarse y aparece en `show cgnat drops`. Si una aplicación entrante dejó de funcionar justo después del cambio, vuelva a `filter endpoint-independent`.

# Ver también

* [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) — la visión general
* [Fragmentos y errores ICMP](/s/wiki-es/doc/fragmentos-y-errores-icmp-vcGfOhBZR7)
