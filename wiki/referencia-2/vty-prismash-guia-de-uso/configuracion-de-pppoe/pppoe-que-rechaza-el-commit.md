# PPPoE: qué rechaza el commit

Antes de aplicar cualquier cosa, el `commit` (y el `commit check`) revisa el PPPoE y el RADIUS. Esta página lista cada rechazo y su motivo, para que usted entienda el mensaje y sepa qué corregir.


:::info
**En pocas palabras:** el equipo rechaza lo que dejaría a suscriptores sin atención, sin dirección, sin traducción o con la dirección de otro. No se aplica nada mientras haya un rechazo.

:::

# Falta lo esencial

| Situación | Por qué se rechaza |
|-----------|--------------------|
| Sin `interface`, sin `gateway` | El plano de control no tendría dónde atender ni qué dirección usar. |
| Sin servidor en `aaa` > `radius` y sin `local-user` | Nadie para autenticar. |
| Servidores en `aaa` > `radius`, ninguno que autentique (todos `role acct`) | Nadie para autenticar. |
| Sin `address-pool` y sin RADIUS | Nadie para entregar dirección. |
| `ipv6` sin `ipv6 prefix-pool` y sin RADIUS | Ninguna sesión tendría prefijo de WAN, y sin él el CPE no pide el delegado. |

# Interfaces de acceso

| Situación | Por qué se rechaza |
|-----------|--------------------|
| Interfaces de acceso en dos placas | El PPPoE del dataplane responde desde una sola MAC. |
| Una subinterfaz con dos etiquetas (QinQ) | El PPPoE del dataplane lee una sola etiqueta. |
| Una subinterfaz sin `vlan <id>` en su bloque | No habría etiqueta en la que atender. |
| Dos interfaces de acceso con la misma VLAN | Las dos serían el mismo puerto. |
| Una interfaz que el dataplane no tiene | Nada que atender en ella. |

# Direcciones

| Situación | Por qué se rechaza |
|-----------|--------------------|
| Dos pools IPv6 que se superponen | El mismo prefijo iría a dos suscriptores. |
| Un `address-pool` con cualquier parte fuera del `prefix-inside` de todo pool del CGNAT (y fuera de todo `deny` de un `prefix-list-inside`), o un cambio en el CGNAT que lo deje así | Esos suscriptores se conectarían y tendrían todo su tráfico descartado. |

# Disconnect, CoA y secretos

| Situación | Por qué se rechaza |
|-----------|--------------------|
| `dynamic-authorization listen` sin `client`, o `client` sin `listen` | Nadie podría firmar una solicitud, o no habría dónde recibirla. |
| `dynamic-authorization listen` en una dirección que el equipo no tiene, o en una interfaz de una VRF que no es la de gestión | El receptor no se abriría, y Disconnect y CoA quedarían sin respuesta sin nada en pantalla. |
| Un secreto con espacio, coma, comillas o `#` (rechazado ya al escribirlo) | Rompería la configuración generada. |

El `session-limit` también tiene techo: más de 100.000, o más de lo que soporta la RAM del equipo, se rechaza (vea [PPPoE: las declaraciones del bloque pppoe](/s/wiki-es/doc/pppoe-las-declaraciones-del-bloque-pppoe-ECtxMf9osv)).

# Ver también

* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — la visión general
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el `prefix-inside` que cubre las direcciones de las sesiones
