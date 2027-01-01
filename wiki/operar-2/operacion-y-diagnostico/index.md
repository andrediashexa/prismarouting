# Operación y diagnóstico

Por dónde empezar cuando alguien reclama, las reglas que evitan incidentes y el orden en que arranca la máquina. Es para quien tiene el equipo en producción.


:::info
**En pocas palabras:** primero averigüe **cuántos** fueron afectados (un suscriptor, todos, o un servicio). Eso ya señala el comando correcto. Después use la tabla de preguntas y la de síntomas conocidos.

:::

# Primero: ¿cuántos fueron afectados?

| Quién reclamó | Empiece por | Qué buscar |
|---------------|-------------|------------|
| un suscriptor | `show cgnat subscriber <ip>` | `not inside any configured pool`: el prefijo interno del pool no cubre la IP. Bloque lleno: `max-blocks` / `block-size`. Normal: siga con `show cgnat drops`, y busque `no pool for source address` o uRPF bloqueando |
| todos, de una vez | `show cgnat history` | un cambio de mapeo |
| un servicio específico | el pool del cliente | FTP/RTSP/PPTP: ALG. Se traba a mitad de camino: `tcp-mss` |

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [Diagnóstico: qué comando responde cada pregunta](/s/wiki-es/doc/diagnostico-que-comando-responde-cada-pregunta-0XSrVF9iD6) | La pregunta del ticket junto al comando que la responde |
| [Diagnóstico: síntomas conocidos](/s/wiki-es/doc/diagnostico-sintomas-conocidos-voJeTB8ZM6) | Síntoma, causa probable y qué hacer, y dos trampas |
| [Diagnóstico: errores de CRC en un puerto óptico](/s/wiki-es/doc/diagnostico-errores-de-crc-en-un-puerto-optico-EU4saQht7P) | Cómo comparar la luz de los dos lados para encontrar la fibra o el módulo defectuoso |
| [Reglas que evitan incidentes](/s/wiki-es/doc/reglas-que-evitan-incidentes-JvnIAEVaXt) | Las reglas que evitan incidentes |
| [Servicios y orden de arranque](/s/wiki-es/doc/servicios-y-orden-de-arranque-xVP9rtwDSR) | Los servicios, el orden de arranque y qué hace cada uno |

# Ausencias conocidas

No reporte estos puntos como fallas: son decisiones registradas.

| Ausencia | Por qué |
|----------|---------|
| **Sincronización de sesiones en el failover** | rechazada por costo. El par activo/standby existe y preserva la dirección pública y el bloque de puertos; las conexiones en curso se caen, como en cualquier NAT |
| **Cifras de throughput** | los bits por segundo no se midieron en una placa que DPDK controle de forma nativa. Lo que **sí** se midió es cuánto le cuesta un paquete a los nodos de traducción, en ciclos de CPU. Cualquier cifra en bit/s no está verificada |
| **Log por flujo** | rechazado por diseño |
| **Migración gradual de pool** | daría dos mapeos para un suscriptor, y el cálculo inverso no sabría distinguirlos. Eso renunciaría justamente a la propiedad que el modo determinístico existe para ofrecer |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX): la referencia de cada comando de diagnóstico
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z): los mismos números en el NMS
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): la corrección, después del diagnóstico
