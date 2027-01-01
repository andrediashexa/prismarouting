# Cómo llega el nombre al registro

Esta página explica en qué momento el equipo toma el nombre del suscriptor, cómo aparece en cada transporte y qué pasa cuando el equipo no sabe quién era.


:::info
**En pocas palabras:** el nombre se toma **en el instante de la asignación**, y la liberación repite el mismo nombre. Una dirección desconocida sale como `unknown`, y el registro sale igual. El nombre va en el IPFIX sobre TCP y en el syslog; el UDP no lleva identidad.

:::

# Cuándo se toma el nombre

* **La identidad se toma en el instante de la asignación**, no en el momento en que sale el registro. Entre una cosa y otra el lease pudo haber cambiado de dueño, y un registro que nombra a quien tiene la dirección después estaría bien formado, guardado y equivocado.
* **La liberación repite el nombre que dijo la asignación.** El bloque guarda el nombre con el que fue anunciado, y el registro de liberación vuelve a leer ese nombre, aunque la tabla haya cambiado en el medio (un lease que cambió de dueño, un `Stop` de RADIUS, un mapa reescrito). Así cualquiera de los dos registros responde solo a una orden judicial, y lo que dice sobre el mes pasado es lo que era verdad el mes pasado.
* Cuando no hay nombre guardado (un suscriptor que la tabla nunca tuvo), la liberación consulta la tabla vigente en ese instante.

# Cuando el equipo no sabe

**Una dirección que el equipo no conoce se convierte en** `**unknown**`**, y el registro sale igual.** Un registro que falta es peor que un registro incompleto, y el colector necesita distinguir "el equipo no sabe" de "el equipo no lo dijo".

# Es un dato personal

**Nada imprime una entrada.** `show cgnat identity` dice cuántas entradas existen y cuándo se leyó el archivo. En un equipo sin tabla, dice que todo registro va a decir `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

Ninguna otra pantalla de este equipo lleva identidad. Su presencia en el log es la razón por la que el log está protegido.

# En cada transporte

| Transporte | Cómo va el nombre |
|------------|-------------------|
| syslog     | `subscriberId`, dentro del dato estructurado |
| IPFIX sobre TCP | elemento **371** `userName` |
| IPFIX sobre UDP | no va: sigue con los siete campos de la RFC 8158, sin identidad |


:::info
El id del template del registro de bloque pasó de 256 a 258 por causa de la identidad. IPFIX no permite que un id signifique dos conjuntos de campos, y un colector con el 256 en caché leería los primeros bytes de la identidad como id de pool. Si su colector guarda templates, simplemente va a esperar el nuevo, que el equipo reenvía cada minuto.

:::

# Suscriptor solo IPv6, de un pool NAT64

En un [pool NAT64](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS), quien nombra al suscriptor es el `Delegated-IPv6-Prefix` (atributo 123 de la RFC 4818), el prefijo que delegó el BNG.

* El registro lleva el nombre de la delegación que **cubre** el prefijo del suscriptor: un /56 delegado a cada cliente de un pool cortado en /56, o un /48 que cubre todos los /56 de una empresa.
* Una delegación más larga que el suscriptor (un /60 dentro de un /56) cubre solo parte de él, y el registro dice `unknown`.
* Una delegación nueva reemplaza a cualquier otra con la que se superponga: el prefijo delegado ahora es de ese cliente, y la entrada antigua es un `Stop` que no llegó.

# Cuando el propio equipo es el BNG

Cuando el propio equipo es el BNG (PPPoE), es él mismo quien registra quién tenía cada dirección interna: el historial de sesiones, `show pppoe history`. Se escribe al inicio y al final de cada sesión, con o sin respuesta de RADIUS, encadenado por hashes como el trail de configuración y guardado en el mismo volumen de log.

La dirección interna y el instante de un registro de bloque llevan al suscriptor con `show pppoe history address <dirección> at <hora>`. Vea [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M).

# La contabilidad se lee todo el tiempo

**La contabilidad se lee cada segundo, con o sin exportación activada.** Antes, solo se leía después de que salía el primer template IPFIX (hasta un intervalo de template después de `logging enable`), y todo bloque asignado en ese lapso salía como `unknown` aunque el BNG ya hubiera dicho quién era.

# Próximo paso

[Cuando su colector solo habla syslog](/s/wiki-es/doc/cuando-su-colector-solo-habla-syslog-EEdBanKrW6)
