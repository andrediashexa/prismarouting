# SNMP y API de gestión en prismash

Esta página reúne las dos formas en que otros sistemas leen el equipo: el agente **SNMP** (para su NMS, como Zabbix) y la **API de gestión gRPC** (para la interfaz web e integraciones). Forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).


:::info
**En pocas palabras:** el SNMP es de solo lectura y viene desactivado; actívelo con una comunidad o un usuario v3 y una dirección de escucha que el NMS alcance. La API viene desactivada; necesita certificados (TLS mutuo), una cuenta del equipo y una dirección de la red de gestión.

:::

# Los términos

* **SNMP** es el protocolo con el que los sistemas de monitoreo (NMS) consultan contadores de los equipos. La **MIB** es el "diccionario" de lo que responde el equipo.
* **gRPC** es un protocolo de API. Aquí se usa con **TLS mutuo**: el equipo y el cliente se identifican por certificado.

# Por dónde empezar

Para poner el equipo en el NMS, empiece por [SNMP: el agente y los usuarios v3](/s/wiki-es/doc/snmp-el-agente-y-los-usuarios-v3-gThI47Ofc4). Para activar la API, por [API de gestión: cómo activarla](/s/wiki-es/doc/api-de-gestion-como-activarla-950crWhUjz).

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [SNMP: el agente y los usuarios v3](/s/wiki-es/doc/snmp-el-agente-y-los-usuarios-v3-gThI47Ofc4) | Cada comando `snmp`, los valores por defecto, SNMPv3 y los archivos para el NMS |
| [Política de enrutamiento: qué verifica la VTY](/s/wiki-es/doc/politica-de-enrutamiento-que-verifica-la-vty-fyxP9Hx1go) | Cómo verifica la VTY las prefix-lists y route-maps, y qué pasó a significar `commit complete` |
| [API de gestión: cómo activarla](/s/wiki-es/doc/api-de-gestion-como-activarla-950crWhUjz) | Los certificados, la cuenta y la dirección |
| [API de gestión: qué ofrece](/s/wiki-es/doc/api-de-gestion-que-ofrece-awLkv6lIOU) | Qué lee, escribe y sigue en vivo la API, versión por versión |

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — qué responde el agente SNMP
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — roles, servicios, límites y health check
