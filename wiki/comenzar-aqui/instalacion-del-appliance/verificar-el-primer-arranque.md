# Verificar el primer arranque

Esta página indica qué mirar en el primer arranque sin el medio para saber que la instalación es válida.

# Lo que debe mostrar la consola

* El informe del self-test, **sin ninguna línea** `**[FAIL]**`.
* Entre ellas, `binary API registered, so pools can be configured`. Sin ella el equipo enruta y responde, pero no se puede crear ningún pool.
* Si usted respondió una placa de gestión: una línea `managed on <placa>` con la dirección debajo. Por ahí llega al equipo sin volver a la consola. Si respondió `none`: la línea `[info] no management network was asked for at install time`.
* `the dataplane runs in a container on this box` y `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table`.

## Qué significa la línea del backplane

El equipo instalado ejecuta en contenedores el dataplane, el enrutamiento, el plano de gestión (donde está la VTY) y el exportador de registros del CGNAT. El plano de gestión habla con el sistema por una red interna en `128.0.0.0/8`, que está en una tabla de rutas propia (una VRF, una tabla de rutas separada de la principal). Por eso las direcciones reales en `128.x` siguen siendo alcanzables, por el equipo y por los suscriptores.

# Qué verificar en la VTY

* `show version` responde con la versión de Prisma Routing, del dataplane y del enrutamiento.
* Usted puede entrar con la contraseña definida durante la instalación.


:::info
El medio de cada versión se instala en disco y se arranca sin el medio antes de publicarse. Arrancar la imagen live prueba que arranca, no que produce un appliance que funciona.

:::

# Cómo saber si salió bien


:::success
Self-test **sin** `[FAIL]` y `show version` respondiendo: la instalación es válida. "Listo" por sí solo no basta: es la línea de la API binaria la que dice que se puede crear un pool. El próximo paso es [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

:::
