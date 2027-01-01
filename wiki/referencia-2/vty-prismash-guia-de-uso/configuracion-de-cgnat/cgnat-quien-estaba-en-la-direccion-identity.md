# CGNAT: quién estaba en la dirección (identity)

Esta página muestra cómo hacer que el registro del CGNAT traiga la identidad del suscriptor, y no solo la dirección privada. Sirve para quien responde órdenes judiciales.


:::info
**En pocas palabras:** una orden judicial nombra a una persona; el registro nombra una dirección privada en un instante. Con `identity`, el equipo lee quién estaba en esa dirección en el instante de la asignación y lo pone en el registro. Nadie necesita cruzar dos bases bajo presión.

:::

# Los términos

**RADIUS** es el servidor que autentica a los suscriptores; el **accounting** son los mensajes que el BNG (el concentrador de los suscriptores) le envía diciendo quién se conectó y con qué dirección.

# De dónde puede venir la identidad

Todos los comandos están dentro de `nat` > `cgnat`.

| Comando | De dónde viene la identidad |
|---------|-----------------------------|
| `identity file <ruta>` | un archivo con una línea por suscriptor: `<dirección-interna> <identidad>` |
| `identity dhcp-leases <ruta>` | el archivo de leases del servidor DHCP (formato ISC dhcpd); solo cuenta el lease activo |
| `identity radius secret <secreto> [port <n>]` | el accounting RADIUS que el BNG ya envía; sin `port`, 1813 |
| `identity radius disable` | deja de escuchar el accounting |
| `identity none` | ninguna tabla: todo registro dice `unknown` |

# Qué saber

* El equipo **no** es un servidor RADIUS. Solo escucha el accounting, verifica cada paquete con el secreto compartido y descarta sin respuesta lo que no coincide.
* Sin `secret`, el `commit` rechaza la línea.
* La ruta del archivo es configuración; el contenido del archivo no lo es.
* **Ninguna pantalla muestra una identidad.** `show cgnat identity` dice cuántas tiene el equipo y cuándo las leyó.
* El secreto del RADIUS sale como `<set, not shown>` en el `show running-config`.

# Cómo saber si salió bien

Ejecute `show cgnat identity`: debe mostrar cuántas identidades tiene el equipo y cuándo las leyó.

# Próximo paso

* [CGNAT: timeouts globales](/s/wiki-es/doc/cgnat-timeouts-globales-BPvVGjENRM)
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — la visión general
