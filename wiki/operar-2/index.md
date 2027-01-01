# Operar

Esta sección es para cuando el equipo ya está en producción. Aquí están las tareas del día a día, el diagnóstico cuando algo falla y la retención de registros que exige la ley.


:::info
**En pocas palabras:** antes de tocar algo, lea las tres reglas al final de esta página. Evitan los incidentes más comunes. Después, elija en la tabla la página de la tarea que tiene entre manos.

:::

# Tareas y diagnóstico

| Página | Responde |
|--------|----------|
| [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) | Tareas concretas, con los comandos en orden |
| [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) | Por dónde empezar cuando alguien reclama, y el orden de arranque |
| [El equipo arrancó y no reenvía](/s/wiki-es/doc/el-equipo-arranco-y-no-reenvia-DtycFpWiAw) | Qué dice el autotest, dónde el equipo explica por qué se detuvo el dataplane, y cómo volver a reenviar |
| [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) | El camino que cuesta una parada y el que no |
| [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) | `system upgrade`, el paquete a mano, y cuándo la reinstalación es inevitable |

# Comportamiento del CGNAT

| Página | Responde |
|--------|----------|
| [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) | Los tres rechazos, bloques extendidos y límites por suscriptor |
| [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) | Si juegos, cámaras y peer-to-peer funcionan detrás de este CGNAT |
| [Protocolos y ALGs](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) | Qué pasa solo, qué necesita un ALG y qué no está soportado |
| [Reenvío de puertos](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) | Abrir un puerto de entrada sin vender una dirección pública |
| [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) | Poner en marcha un pool NAT64 para suscriptores solo IPv6: rutas, PREF64, DNS64, registros por el prefijo y el par |
| [uRPF y orígenes falsificados](/s/wiki-es/doc/urpf-y-origenes-falsificados-E8NumaaxV4) | La defensa que impide que el log quede equivocado con toda confianza |

# Red, gestión y alta disponibilidad

| Página | Responde |
|--------|----------|
| [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc) | Dos equipos, VRRP en los dos puertos, el archivo del par y cómo probar la conmutación |
| [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) | Poner la placa de gestión en una VRF propia, para que la ruta por defecto de la tabla principal quede para los suscriptores y la gestión siga por su propio gateway |
| [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) | Qué ve su NMS, y qué falta para verlo todo |
| [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) | Qué registra el equipo (commits, reinicios, enlaces, sesiones, logins), cómo leerlo con `show log` y enviarlo al syslog del NOC con `system` > `logging` — no los registros del CGNAT |

# Registros que exige la ley

| Página | Responde |
|--------|----------|
| [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) | Adónde van los registros (IPFIX o syslog), qué llevan, y cómo probar que el registro de auditoría no fue editado |
| [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V) | Por qué el equipo exporta y no almacena, qué transporte elegir, qué debe conservar el colector y qué sucede cuando se cae |

# Las tres reglas que evitan incidentes

Un **pool** es el conjunto de direcciones públicas que el CGNAT reparte entre los suscriptores. En un pool **determinístico**, cada suscriptor tiene siempre la misma dirección pública y el mismo bloque de puertos, calculados por fórmula. En un pool **BPA**, el bloque se entrega bajo demanda.


1. **Cambiar el mapeo de un pool tira todas sus sesiones.** Cambiar el prefijo, `block-size`, `ports`, `policy`, `mode`, `reserve` o la VRF reconstruye el pool.
   * En un pool determinístico, cuando algunos suscriptores cambiarían de dirección o de bloque, el `commit` rechaza el cambio y muestra cuántos. Solo lo aplica después de recibir `commit remap`.
   * En los demás casos (pool BPA, cambio de VRF, cambio de modo), lo aplica sin preguntar.
2. **Un cambio remoto va con** `**commit confirmed**`**.** Si el cambio corta su propio acceso, el equipo se recupera solo. Quien deshace es el equipo, no su sesión: salir de la VTY o perder el SSH no cancela nada. Solo un nuevo `commit` confirma.
3. `**commit**` **no es** `**save**`**.** El `commit` hace que el cambio valga ahora. El `save` hace que el cambio sobreviva al arranque. Después de actualizar la versión, ejecute `save` antes de reiniciar: el equipo puede rechazar el archivo guardado en la forma antigua y arrancar sin configuración.

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX): la referencia de los comandos de diagnóstico
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): qué campos tiran sesiones y cuáles no
