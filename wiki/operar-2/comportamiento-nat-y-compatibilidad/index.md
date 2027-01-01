# Comportamiento NAT y compatibilidad

Esta página dice si las aplicaciones de sus suscriptores van a funcionar detrás de este CGNAT, y qué cambia cuando usted endurece el filtrado. Es para quien recibe reclamos de juegos, cámaras, VoIP o peer-to-peer.


:::info
**En pocas palabras:** Prisma es **full cone**: el puerto externo de un suscriptor es el mismo para cualquier destino, cualquier host puede responderle, y un suscriptor alcanza a otro por la dirección pública. Todo el tráfico de un suscriptor sale, siempre que es posible, por la misma dirección pública.

:::

# Este equipo es full cone

**Full cone** es el comportamiento de NAT más amigable para las aplicaciones: una vez abierto, el puerto externo del suscriptor funciona como un puerto fijo suyo, con cualquier destino. Son tres propiedades, y las tres están presentes:

| Propiedad | RFC 4787 | Qué significa en la práctica |
|-----------|----------|------------------------------|
| Mapeo independiente del destino | REQ-1    | un socket interno mantiene el mismo puerto externo hable con quien hable |
| Filtrado independiente del destino | REQ-8    | cualquier host puede alcanzar un mapeo abierto |
| Hairpinning | REQ-9    | un suscriptor alcanza a otro por la dirección pública |

Esto no es una promesa: cada una se verifica **sobre el paquete**. La tercera se verifica entregando un paquete que viene de un host con el que el suscriptor nunca habló.

# Un suscriptor, una dirección pública

Una cuarta propiedad es el **emparejamiento de dirección** (RFC 4787 REQ-2, que la RFC 6888 convierte en el comportamiento exigido de un CGN): todo el tráfico de un suscriptor sale por la **misma** dirección pública.

Por qué importa: un suscriptor que envía desde una dirección y recibe en otra rompe las aplicaciones que verifican de dónde vino la respuesta. Ven dos pares diferentes donde hay uno solo.

| Dónde | Cómo queda |
|-------|------------|
| pool determinístico sin `reserve` | siempre emparejado: el suscriptor tiene un solo bloque, y la fórmula lo pone en una sola dirección |
| pool dinámico, o determinístico con `reserve` | **preferencia**, no regla (vea abajo) |

En el segundo caso, cuando el suscriptor llena el bloque y recibe otro (hasta `max-blocks`), o recibe varios de una vez con `initial-allocation`, el equipo busca primero un bloque libre en la dirección pública que ya usa. Si no hay, toma uno en otra dirección en vez de rechazar, porque rechazar le costaría tráfico al cliente.

Por ser preferencia, el equipo muestra la tasa de **su** pool en vez de prometer una. En `show cgnat blocks`, todo pool en el que un suscriptor puede recibir más de un bloque trae una línea que empieza con `RFC 4787 REQ-2 paired:`, con cuántas extensiones cayeron en la dirección del propio suscriptor frente al total. Una tasa lejos de "todas" indica un pool justo de direcciones públicas, no un defecto: es el número que hay que llevar a la conversación sobre capacidad.

# El límite honesto

La sesión recuerda **una** dirección remota, actualizada con cada paquete de salida. Un puerto de origen reutilizado para dos remotos solo acepta respuesta del más reciente.

Es una aproximación, y se dice porque quien opera necesita saber dónde se detiene. Rastrear el conjunto de remotos exigiría guardar estado por remoto en un camino de datos cuyo propósito es justamente no tener ninguno.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Hairpinning: un suscriptor que alcanza a otro](/s/wiki-es/doc/hairpinning-un-suscriptor-que-alcanza-a-otro-ypmhtgBgFe) | Por qué algo funciona desde la calle pero no desde el vecino del mismo proveedor |
| [Filtrado: quién puede responder](/s/wiki-es/doc/filtrado-quien-puede-responder-yh3t0hLRDc) | `endpoint-independent` o `address-dependent`, y el costo de cada uno |
| [Fragmentos y errores ICMP](/s/wiki-es/doc/fragmentos-y-errores-icmp-vcGfOhBZR7) | Fallas intermitentes, "algunos sitios no cargan" y `traceroute` que no funciona |

# Síntoma, causa y qué hacer

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| Cámara o servidor en casa funciona para todos, menos para clientes del mismo proveedor | hairpinning    | vea [Hairpinning](/s/wiki-es/doc/hairpinning-un-suscriptor-que-alcanza-a-otro-ypmhtgBgFe) y `show cgnat drops` |
| Aplicación entrante (juego, peer-to-peer) dejó de funcionar después de cambiar el filtro | `filter address-dependent` | vea [Filtrado](/s/wiki-es/doc/filtrado-quien-puede-responder-yh3t0hLRDc) |
| La aplicación desconfía de la dirección de origen | suscriptor saliendo por dos direcciones públicas | revise la línea `RFC 4787 REQ-2 paired:` en `show cgnat blocks` |
| DNS grande, VPN o juego fallan de vez en cuando | fragmentos     | vea [Fragmentos y errores ICMP](/s/wiki-es/doc/fragmentos-y-errores-icmp-vcGfOhBZR7) |
| La conexión abre y se traba en el primer paquete grande | PMTUD (aviso ICMP de tamaño) | vea [Fragmentos y errores ICMP](/s/wiki-es/doc/fragmentos-y-errores-icmp-vcGfOhBZR7) |

# Cómo verificar

```
show cgnat subscriber <ip-interno>
show cgnat drops
show cgnat blocks
```

* Si una aplicación entrante no funciona, `show cgnat drops` separa el motivo: el paquete sin sesión en el puerto se cuenta aparte de un hairpin que salió bien.
* Si el reclamo es de una aplicación que desconfía de la dirección de origen, la línea `RFC 4787 REQ-2 paired:` de `show cgnat blocks` dice cuánto del pool está emparejado.

# Ver también

* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) — cuando el problema no es el filtrado, sino que el protocolo lleva la dirección en el payload
* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — los bloques extendidos, de donde viene la tasa de emparejamiento
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — `filter` y los demás campos aplicados sin reconstruir
* [Timeouts y los pisos de las RFC](/s/wiki-es/doc/timeouts-y-los-pisos-de-las-rfc-IgDiScQthb) — la otra causa común de "se desconecta solo"
