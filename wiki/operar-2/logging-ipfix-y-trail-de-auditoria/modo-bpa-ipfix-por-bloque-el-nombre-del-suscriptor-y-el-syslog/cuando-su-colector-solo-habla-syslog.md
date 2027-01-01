# Cuando su colector solo habla syslog

Esta página muestra cómo exportar los registros de conexión como líneas syslog, para el colector que no lee IPFIX, y cómo leer esas líneas.


:::info
**En pocas palabras:** `logging syslog <colector> enterprise <n>` exporta los mismos eventos como líneas RFC 5424, sobre TCP, puerto 601 de forma predeterminada, con spill en disco. El **número de empresa es obligatorio** y es suyo. La hora es la misma del IPFIX, en UTC, con milisegundos.

:::

# Activar

La mayoría de los colectores de los proveedores lee syslog y nada más. Los mismos eventos salen como líneas **RFC 5424**, sin cambiar lo que se registra: un registro por asignación y por liberación, nunca por flujo.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

* El transporte es TCP, con delimitación por conteo de octetos (RFC 6587): el tamaño y un espacio antes de cada línea. El puerto predeterminado es el 601.
* Si el colector se cae, los bytes van a un archivo de spill en el propio equipo y vuelven al reconectarse, en orden, como en el IPFIX sobre TCP. Cada transporte tiene su propio archivo.
* Syslog e IPFIX pueden estar activos al mismo tiempo: el colector del proveedor leyendo syslog y otro leyendo IPFIX. `logging syslog disable` desactiva solo el syslog.

## El número de empresa es suyo

**El número de empresa no tiene valor predeterminado.** La RFC 5424 reserva un nombre de dato estructurado sin sufijo `@empresa` para los nombres registrados en la IANA, y este producto no tiene uno. Inventar uno pondría, en el log de todo operador, un nombre que mañana significa otra cosa para quien lo registre.

Entonces el equipo **rechaza** el comando sin `enterprise <n>`: en el prompt, donde se puede resolver, y no en un año de líneas que el colector interpretó mal.

## Errores de tipeo

| Usted escribió | El equipo dice |
|----------------|----------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, con el porqué |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listando las que sí lo son |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# Cómo leer una línea

Una línea de asignación llega así:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(Aquí está cortada en tres líneas para que quepa en la página; llega como una sola línea.)

El campo que viene después de `prisma-cgnat -` dice qué es la línea, y es por él que se filtra:

| Nombre | Evento |
|--------|--------|
| `BLOCK-ALLOC` | bloque asignado (`natEvent` 16) |
| `BLOCK-RELEASE` | bloque liberado (`natEvent` 17); la frase del final dice `released` en lugar de la flecha |
| `PORTS-EXHAUSTED` | puertos agotados (`natEvent` 12) |
| `BOOT-MARKER` | el marcador de reinicio, con el instante en que empezó esta encarnación del dataplane |

* `subscriberId` viene siempre: con el nombre de la tabla de identidad, o `unknown` cuando el equipo no sabe quién estaba en la dirección.
* **La hora es la misma del registro IPFIX, con la misma precisión de milisegundos, en UTC.** Es lo que permite poner los dos lado a lado. Un log cuyo reloj no se puede comparar con el otro no corrobora nada, y corroborar es la razón de existir de un segundo transporte.

# Cómo saber si salió bien

`show cgnat logging` muestra la parte del syslog como `connected`, y el colector recibe líneas `BLOCK-ALLOC` y `BLOCK-RELEASE`. `monitor cgnat logging raw` muestra la línea exactamente como la recibe el colector.

# Ver también

* [Modo BPA: IPFIX por bloque, el nombre del suscriptor y el syslog](/s/wiki-es/doc/modo-bpa-ipfix-por-bloque-el-nombre-del-suscriptor-y-el-syslog-zz3Rgj9j6c) — la visión general
