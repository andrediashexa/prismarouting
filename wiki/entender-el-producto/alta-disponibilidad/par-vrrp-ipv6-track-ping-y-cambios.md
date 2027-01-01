# Par VRRP: IPv6, track, ping y cambios

Esta página reúne las reglas del enrutador virtual que más afectan en la práctica: IPv6 y NAT64, el `track`, el ping a la dirección virtual, el tiempo de conmutación y lo que pasa cuando usted cambia un enrutador.


:::info
**En pocas palabras:** el IPv6 entra bajo el mismo `vrid`; el `track` debe llevar la prioridad por debajo de la del compañero; monitoree la dirección propia, no la virtual; y cambiar un enrutador virtual que ya existe provoca dos conmutaciones.

:::

# IPv6 y un pool NAT64 en el par

Una dirección IPv6 bajo el mismo `vrrp <vrid>` (primero una link-local, después la global) crea el enrutador virtual IPv6 de ese id junto al IPv4. Tiene la misma prioridad, el mismo `track` y la misma preempción.

Eso es lo que hace que un pool NAT64 cambie de equipo: el gateway de los suscriptores IPv6 acompaña al equipo que retiene las direcciones públicas.

* La MAC virtual del IPv6 es `00:00:5e:00:02:<vrid>`.
* El `commit check` rechaza un enrutador IPv6 sin link-local.
* El `commit check` avisa cuando un par tiene pool NAT64 y ningún enrutador IPv6.

# `track`: la falla que el resto no cubre

Un equipo con el uplink desconectado sigue vivo y sigue anunciando. Retiene la dirección del gateway y no alcanza nada. Con `track`, la prioridad baja según el decremento y el compañero asume.

* Elija el decremento de forma que la caída lleve la prioridad **por debajo** de la del otro (200 − 150 = 50, por debajo de 100).
* Un enrutador solo considera en servicio una interfaz rastreada que tenga una dirección de su familia.
* Para el enrutador IPv6, el equipo habilita IPv6 por sí solo en la interfaz rastreada.
* Para el IPv4, la interfaz rastreada necesita una dirección IPv4, y el `commit check` avisa cuando falta.

# La dirección virtual no responde ping

Quien no es dueño de la dirección no responde ICMP por ella. Es el estándar de la RFC 5798 (sección 6.4.3).

* El monitoreo debe hacer ping a la dirección **propia** de cada equipo: es la que dice si ese equipo está vivo.
* La dirección virtual solo dice cuál de los dos la tiene.
* El reenvío **a través** de ella funciona normalmente.

# Tiempo, preempción y cambios

* **Intervalo de anuncio:** no es configurable. Es el estándar de un segundo de la RFC, lo que deja una conmutación en torno a tres segundos y medio. Tiene que ser igual en los dos equipos, y un ajuste por equipo sería una forma por equipo de equivocarse.
* **Preempción activada:** decide la prioridad de la configuración. Un equipo que vuelve retoma el servicio: el par termina donde dice la configuración, no donde lo dejó la última falla.
* `**commit check**`**:** rechaza lo que el `commit` no podría aplicar: un enrutador virtual sin dirección, y un `track` o un `vrrp` en una interfaz que el dataplane no tiene.


:::warning
**Cambiar un enrutador virtual es una conmutación, no un ajuste.** Un enrutador virtual no se edita en el lugar. Cualquier campo modificado en un enrutador que ya existe hace que el equipo deje de anunciar mientras se rehace. El compañero asume la dirección y la preempción la devuelve: dos elecciones, a pocos segundos una de otra, y las conexiones en curso se caen en las dos. El `commit` lo dice antes de aplicar. Crear un enrutador nuevo no cuesta nada, porque no hay dirección que perder.

:::

# Próximo paso

* [Qué mide la prueba de aceptación](/s/wiki-es/doc/que-mide-la-prueba-de-aceptacion-3TtCvWvWSc)
