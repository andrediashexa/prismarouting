# show cgnat: las preguntas del CGNAT

Esta página lista los comandos `show cgnat` y muestra cómo leer los que más aparecen en una investigación. Úsela cuando un suscriptor reclama, cuando se pierden paquetes o cuando un ALG o un reenvío de puerto no funciona.


:::info
**En pocas palabras:** los cuatro primeros (`subscriber`, `translation`, `top`, `drops`) responden la pregunta de un operador en lugar de informar un contador. Todos toman la respuesta del **dataplane** (la parte del equipo que reenvía y traduce los paquetes), y todos se responden aquí, sin bajar a la línea de comandos del dataplane.

:::

# Ejemplo: qué ALG tiene el dataplane

Un **ALG** es un ayudante que lee dentro de protocolos como FTP y SIP y corrige las direcciones y puertos que llevan, para que pasen por el NAT.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

* La primera línea es el pool (`provider-a`).
* Debajo vienen los **cinco** ALG del producto, uno por línea: el nombre, `on` u `off`, y la descripción que imprime el equipo en inglés.
* Es la pantalla para "las transferencias FTP de este cliente se traban": dice si el ALG está activado **en el dataplane**, que no es la misma pregunta que si está en el archivo.

# Los comandos

## Preguntas sobre suscriptores

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat subscriber` | `<dirección-interna>` | Todo sobre un suscriptor |
| `show cgnat translation` | `<dirección-pública> <puerto> [at <tiempo>]` | Quién estaba detrás de una dirección pública y un puerto; con `at`, en un instante pasado. Vea [show cgnat translation](/s/wiki-es/doc/show-cgnat-translation-de-quien-era-la-ip-y-el-puerto-HC3bgH6kcY) |
| `show cgnat top` | `[<n>]`   | Los suscriptores más cerca de agotar sus bloques |
| `show cgnat drops` |           | Por qué no pasaron los paquetes |

## Capacidad y estado

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat pool` | `[<pool>]` | Los pools configurados, la capacidad de cada uno y la distribución de cuánto usan los suscriptores de su propio bloque. Con el nombre, un solo pool, más lo que traduce y hacia dónde, y de qué prefix-list vino cada lado |
| `show cgnat session` |           | Las sesiones activas por thread |
| `show cgnat memory` |           | La memoria del CGNAT: cuánto tiene el heap, cuánto está en uso, cuántas sesiones caben todavía y el valor dado |
| `show cgnat blocks` |           | Los bloques asignados en `mode bpa`, y cuántos retiene un reenvío de puerto |
| `show cgnat identity` |           | Cuántas identidades de suscriptor tiene el equipo y cuándo las leyó; nunca una identidad en sí |

## Registro y auditoría

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat logging` |           | El estado de la exportación de los eventos de bloque: UDP, TCP y syslog |
| `show cgnat history` |           | El registro fechado de configuración |
| `show cgnat history verify` |           | Verifica el encadenamiento de hashes del registro y nombra la primera entrada que no coincide |

## Lo que está haciendo el dataplane

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat alg` |           | Qué ALG tiene activados el dataplane, por pool |
| `show cgnat forward` | `[<pool>]` | Los reenvíos de puerto que tiene el dataplane |
| `show cgnat ha` | `[peer <archivo>]` | Si este equipo y el par mapean a los suscriptores de la misma forma. Sin `peer`, compara con la copia de la configuración del par guardada en el equipo |

## Solo NAT64

`show cgnat` responde por el dataplane entero, NAT44 y NAT64 juntos. Para las preguntas solo de NAT64 están:

* `show nat64 pool`;
* `show nat64 subscriber <dirección-IPv6>`;
* `show nat64 translation <dirección-pública> <puerto>`.

Cada uno rechaza lo que no es NAT64 y dice qué `show cgnat` lo responde.

# `show cgnat alg` y `show cgnat forward`: lo que tiene el dataplane, no lo que dice el archivo

Los dos responden una pregunta distinta de la que responde `show configuration`. El archivo dice lo que se pidió; estos dicen lo que el equipo está haciendo. Las dos cosas pueden separarse sin aviso.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

Cómo leerlo: en el pool `provider-a`, las conexiones TCP a la pública `200.150.0.17:8080` van al suscriptor `100.64.0.5`, puerto 80.

Es lo primero que hay que establecer cuando alguien llama diciendo que el reenvío de puerto no funciona: si el equipo tiene el reenvío. Acepta el nombre de un pool para filtrar: `show cgnat forward provider-a`.

# Lo que trae cada respuesta

| Comando | En la respuesta usted encuentra |
|---------|---------------------------------|
| `show cgnat subscriber <ip>` | La dirección pública, el rango de puertos y `sessions N` |
| `show cgnat subscriber` de una IP fuera de los pools | `not inside any configured pool`: es una respuesta, no un error |
| `show cgnat translation` | El suscriptor, más `FORMULA`/`past or present`, o `BPA` (o `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | Los suscriptores más cargados, con los puertos que retienen (ej.: `3/512`) |
| `show cgnat drops` | La sección *packets that did not get through*, con el motivo, por ejemplo `no pool for source address` |


:::info
`show cgnat drops` **no mezcla éxito con falla.** Los paquetes traducidos aparecen bajo su propio encabezado, fuera de la sección de descartes. VPP (el motor del dataplane) cuenta las dos cosas como si fueran iguales; durante un incidente, no lo son.

:::

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
* [show cgnat translation: de quién era la IP y el puerto](/s/wiki-es/doc/show-cgnat-translation-de-quien-era-la-ip-y-el-puerto-HC3bgH6kcY) — la pregunta de una orden judicial
