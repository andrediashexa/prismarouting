# BGP: validación de origen (RPKI) y operar la sesión

Esta página reúne dos tareas del día a día de un borde BGP: validar el origen de las rutas con RPKI y diagnosticar una sesión que no está haciendo lo que debería. Forma parte de [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx).


:::info
**En pocas palabras:** conecte el equipo a su validador RPKI y niegue solo lo que llegue `invalid`. Para operar, empiece por `show bgp summary`: también le dice si los prefijos de BGP llegaron al reenvío.

:::

# Los términos de esta página

* **RPKI** es el sistema que dice qué AS puede anunciar qué prefijo. Un **ROA** es uno de esos registros.
* El **validador** (o **cache**) es el servidor que descarga los ROA y le entrega la lista lista al enrutador, por el protocolo **RTR**.
* `valid`, `invalid` y `notfound` son las tres marcas que recibe una ruta: coincide, contradice, o ningún ROA la cubre.

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [BGP: validación de origen (RPKI)](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-nI5ucJ9ESw) | Conectar el validador, la política recomendada y las advertencias del `commit` |
| [BGP: cuando el validador RPKI se cae](/s/wiki-es/doc/bgp-cuando-el-validador-rpki-se-cae-fl747iVRi3) | Qué cambia con el cache fuera de servicio y cómo avisa el equipo |
| [BGP: leer la sesión cuando algo está mal](/s/wiki-es/doc/bgp-leer-la-sesion-cuando-algo-esta-mal-jTI3yg5x9R) | `show bgp summary`, `received-routes` y las respuestas cuando el enrutamiento no responde |
| [BGP: clear y mantenimiento sin tirar el tráfico](/s/wiki-es/doc/bgp-clear-y-mantenimiento-sin-tirar-el-trafico-e3Ib6GBYaU) | Reiniciar una sesión y desviar el tráfico con graceful shutdown |

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): la página que reúne este tema
