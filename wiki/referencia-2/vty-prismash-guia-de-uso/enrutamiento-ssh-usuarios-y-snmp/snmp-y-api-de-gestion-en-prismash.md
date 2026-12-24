# SNMP y API de gestión en prismash

El agente SNMP y la API de gestión gRPC, con los certificados. Esta página forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# SNMP

El agente es **de solo lectura por construcción** — no existe un camino de escritura que deshabilitar.

```
configure
 snmp enabled yes|no
 snmp listen-address <dirección> [<dirección> ...]
 snmp port <1-65535>
 snmp enterprise-number <1-4294967295>
 snmp community <string>
 snmp trap-host <dirección> community <string> [inform]
 no snmp enabled|listen-address|port|enterprise-number
 no snmp community <string>
 no snmp trap-host <dirección>
```

| Comando | Qué define | Por defecto |
|---------|------------|-------------|
| `snmp enabled` | corre el agente o no | `no`        |
| `snmp listen-address` | una o más direcciones de escucha, IPv4 e IPv6 | `127.0.0.1` |
| `snmp port` | puerto UDP | `161`       |
| `snmp enterprise-number` | el número bajo el cual se sirve la MIB de Prisma; `no snmp enterprise-number` vuelve al del producto | `67033`, el número de Prisma en la IANA |
| `snmp community` | una comunidad SNMPv2c, de solo lectura; puede haber más de una | ninguna     |
| `snmp trap-host` | adónde enviar las notificaciones: la dirección, la comunidad y, con `inform`, una notificación confirmada en lugar de un trap; una por dirección, y escribir la misma dirección de nuevo la reemplaza | ninguno     |

Con el valor por defecto `127.0.0.1`, el agente solo responde desde dentro del equipo: para que el NMS lo alcance, `listen-address` debe ser una dirección que el NMS alcance.

Para responder en IPv4 e IPv6 al mismo tiempo, liste las dos direcciones en la misma línea, separadas por un espacio — `snmp listen-address 192.0.2.166 2001:db8:1000:6::166`. `api listen-address` acepta la lista de la misma forma. Escuchar en `0.0.0.0` o `::` no es el camino: abriría el servicio también en las interfaces del dataplane, incluidas las públicas.

`no snmp <ajuste>` devuelve el ajuste al valor por defecto de la tabla.

El agente responde **SNMPv2c y SNMPv3**, nunca v1: una comunidad solo vale en v2c, que es la versión con los contadores de 64 bits que usan las interfaces y la MIB del producto.

**Activar el agente sin comunidad y sin usuario v3 se rechaza**: sería un agente que nadie puede consultar. La comunidad y las contraseñas de los usuarios v3 aparecen como `<set, not shown>` en `show configuration`.


:::info
La MIB de Prisma se sirve bajo el número del producto en la IANA, **67033**, sin nada que configurar (desde la 0.149.13). `snmp enterprise-number <número>` la sirve bajo el número de su organización; vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).

:::

Para el NMS, el equipo entrega sus propios archivos: `show snmp mib` imprime la PRISMA-ROUTING-MIB ya bajo el número de empresa del equipo, para cargar en el NMS, y `show snmp zabbix-template` imprime una plantilla de Zabbix 7.0 con el mismo número, para importar - los ítems, los disparadores y un ítem por cada notificación que el equipo envía.

## Usuarios SNMPv3

```
configure
 snmp-user <nombre>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

El agente solo atiende a un usuario v3 con autenticación **y** privacidad: configure los dos, `auth` y `priv`.

## Política de enrutamiento: lo que verifica la VTY

Las prefix-lists y route-maps se escriben en la sintaxis del enrutamiento y él las guarda. La VTY completa los nombres que el equipo ya tiene:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

El autocompletado sale de la misma fuente que responde `show running-config`, así que no ofrece un nombre que el equipo no tiene.

Tres cosas de una prefix-list son del equipo, por encima de la sintaxis del enrutamiento: una entrada acepta `description <texto>` al final, guardada por el equipo porque el enrutamiento no tiene descripción por entrada; `ip prefix-list <lista> insert seq <n> before|after seq <m>` cambia una entrada de lugar, al estilo Junos; e `ip prefix-list <lista> resequence` renumera la lista de 10 en 10. Las descripciones acompañan a las entradas en los dos casos. Para cambiar el nombre de una prefix-list, una route-map o un peer group BGP en todos los lugares que lo citan, use `rename` en el modo de configuración.


:::warning
**Una política necesita los daemons de enrutamiento arriba.** Las prefix-lists y route-maps no pertenecen a ningún protocolo, así que no es `bgpd` quien las guarda — y con el daemon dueño detenido, el enrutamiento **acepta la línea y no guarda nada**, sin error.

`commit` rechaza en ese caso y dice qué daemon falta y qué archivo editar:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

El consejo es **distinto** del que sale para `bgpd`, y a propósito: `zebra`, `mgmtd` y `staticd` no están en `/etc/frr/daemons`, quien los levanta es el propio `frr`. Si uno de ellos no está arriba, no hay línea que habilitar - lo que pasó es que `frr` no terminó de levantarse, y la respuesta está en su journal. Las estáticas responden con la misma frase, cambiando `staticd` por `mgmtd`.

Una estrofa `router bgp` que no va a ninguna parte se nota: ninguna sesión se levanta. Una prefix-list que no va a ninguna parte es invisible hasta que el tráfico que debía filtrarse no se filtra.

:::

Las advertencias del enrutamiento ahora llegan al operador incluso cuando el `commit` tiene éxito:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

Antes esa línea se descartaba, y la persona se iba con una política apuntando a nada.

## Lo que pasó a significar `commit complete`

Después de aplicar, el equipo **lee de vuelta la configuración que FRR está corriendo** y la compara con lo que usted escribió. Si una declaración que introdujo este commit no está ahí, rechaza y dice cuáles.

Esto existe porque la herramienta que aplica la configuración puede terminar con éxito habiendo descartado una línea. El síntoma es el peor que existe: usted sale de la ventana de mantenimiento creyendo que aplicó, y el problema aparece días después, sin que nadie relacione una cosa con la otra.


:::info
**No todo lo que FRR acepta lo guarda, y eso no es un error.** Tres formas, todas medidas en este equipo y no deducidas:

* **Omite.** `ip ospf hello-interval 10` es su valor por defecto, así que lo acepta y no lo graba. Pero `ip ospf dead-interval 40` también es el valor por defecto y ese sí lo graba — es decir, **no se puede predecir por el valor**, es declaración por declaración.
* **Reescribe.** `passive-interface vppwan0` vuelve como `ip ospf passive`, dentro de la estrofa de la interfaz y no de la del router. `continue 20` vuelve como `on-match goto 20`. El propio FRR avisa cuando usted escribe la primera.
* **Ya lo tenía activado.** `neighbor 10.0.0.2 activate` en una familia ipv4-unicast es implícito, así que lo acepta y no graba nada.

El equipo conoce estas formas y no se queja de ellas. Usted no necesita cambiar cómo escribe.

:::

Una línea de route-map o de prefix-list se trata con más rigor. Si el enrutamiento aceptó la sintaxis y el daemon que aplica la política rechazó la línea, `commit` dice `FRR refused <n> line(s) of your route-maps and lists`, lista las líneas y **vuelve al estado anterior**. Una cláusula que perdió un `set` o un `match` sigue corriendo, haciendo lo que nadie escribió, por eso el equipo deshace el commit en lugar de solo avisar.

Si aparece un rechazo aquí, la lectura es: **lo que guarda este equipo y lo que FRR está corriendo no son lo mismo.** `show configuration` muestra la de este equipo; `start shell` y luego `vtysh -c "show running-config"` muestra la de FRR.

# API de gestión (gRPC)

A partir de la versión 0.148.4 el equipo ofrece una API de gestión en gRPC (`prisma.v1`), para la interfaz web y otros sistemas que necesiten configurar y leer el equipo sin pasar por la terminal. **No es una segunda forma de configurar**: cada llamada de configuración es la propia VTY trabajando — el `configure`, las líneas que usted escribiría, el `commit check`, el `commit`, el `commit confirmed`, el `rollback` y el `save` —, así que un rechazo por la API es el mismo rechazo de la VTY, con las mismas palabras, y un cambio hecho por la API aparece en `show running-config`.

Para quien va a escribir el cliente — roles, servicios, límites, health check y el comportamiento en una actualización —, vea [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu).

Viene **desactivada**. Para activarla, usted necesita tres cosas:


1. **Los certificados.** La API solo acepta TLS mutuo: el equipo tiene su propio certificado y solo atiende a quien presente un certificado de cliente firmado por la autoridad (CA) que usted indique. Coloque en `/etc/prisma-routing/api/` los archivos `server.key`, `server.crt` y `clients-ca.crt` (la CA de los clientes). Con OpenSSL, en cualquier máquina (la clave de la CA, `ca.key`, queda fuera del equipo):

```sh
# la CA que firma a los clientes
openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj "/CN=prisma clients" -keyout ca.key -out ca.crt
# el certificado del equipo, con la dirección que usa el cliente
openssl req -newkey rsa:3072 -nodes -subj "/CN=prisma-api" -keyout server.key -out server.csr
printf 'subjectAltName=IP:192.0.2.166\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile server.ext -out server.crt
# el certificado del cliente: el CN es la cuenta del equipo que usa
openssl req -newkey rsa:3072 -nodes -subj "/CN=webui" -keyout webui.key -out webui.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in webui.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile client.ext -out webui.crt
```

En el equipo van `server.key`, `server.crt` y el `ca.crt` con el nombre `clients-ca.crt`; el cliente usa `ca.crt`, `webui.crt` y `webui.key`.


2. **La cuenta.** El certificado del cliente dice, en el campo CN, **qué cuenta del equipo** es. La llamada tiene exactamente los permisos que esa cuenta tiene en la VTY: `prisma-admin` configura todo, `prisma-cgnat` solo el CGNAT, y cualquier otra solo lee; una cuenta con `operator` también actualiza, reinicia y apaga el equipo y reinicia el dataplane. Todo lo que cambia queda registrado en el historial a su nombre. Un CN que no es una cuenta del equipo se rechaza. **Root se rechaza** desde la 0.156.4, salvo que `api permit-root yes` esté configurado: cree una cuenta para el sistema, con `role administrator` si configura todo, en lugar de usar root.
3. **La dirección.** La API escucha **solo en la red de gestión**:

```
configure
api enabled yes
api listen-address 192.0.2.166
api port 50051
commit
```

Activarla sin indicar la dirección se rechaza en el commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

Para desactivarla, `no api enabled` y `commit`.

Lo que ofrece la API, en resumen: abrir una copia de la configuración (la candidata), editarla con las líneas de la VTY, comparar, validar, aplicar (incluso con confirmación), confirmar, volver a una revisión y guardar; leer interfaces, pools, suscriptores, BGP, OSPF, IS-IS, VRRP y bundles; ejecutar cualquier `show`; y recibir en vivo los contadores de las interfaces y los totales del CGNAT. Si alguien cambia la configuración mientras su candidata está abierta, el commit de usted se rechaza mostrando la diferencia, en lugar de pasar por encima.

Desde la 0.149.2 también:

* **lista la tabla de rutas** ya separada en campos (VRF, prefijo, próximos saltos, protocolo, distancia, métrica, si fue la elegida), en páginas, con filtro por VRF, familia, prefijo y protocolo — pensada para la tabla completa: la primera página llega mientras el resto todavía se está leyendo, y la lista entera es una sola fotografía, sin rutas repetidas ni faltantes aunque la tabla cambie en el medio. Y da el conteo por VRF y protocolo;
* informa la **memoria** del equipo en números y la **carga de cada worker** del dataplane — paquetes por llamada y la fracción del tiempo dedicada a paquetes, porque la CPU de un worker que hace polling queda siempre en 100%;
* informa la **velocidad del enlace** de cada interfaz, para calcular la utilización en %;
* guarda **24 horas de historial** de los contadores, una muestra por minuto, que sobrevive a un reinicio de la API (un upgrade, por ejemplo): el gráfico de la interfaz web no recomienza desde cero;
* pone la **revisión** y el **comentario** en la advertencia de cada commit, para que el cliente sepa qué commits fueron suyos;
* responde al **health check** estándar de gRPC, con el mismo certificado de cliente;
* le dice a quien llama **qué cuenta es y su rol** (administrador, operador de CGNAT o solo lectura), sin abrir una candidata.

También lee **en campos el resto de las pantallas del CGNAT**: quién estaba detrás de una dirección pública y un puerto, y si la respuesta vale para cualquier instante (el pool determinístico, por la fórmula) o solo para ahora (un bloque dinámico o de reserva, que ya fue de otro); los suscriptores más cerca de agotar los bloques; los descartes; la memoria y cuántas sesiones caben todavía; los bloques de cada worker; cuántas identidades tiene el equipo (nunca una identidad); la verificación del trail de configuración; los ALG activados en cada pool; los reenvíos de puertos; y si este equipo y el par de HA mapean a los suscriptores de la misma forma. En un pool NAT64 el suscriptor viene como su prefijo IPv6. Cada respuesta trae también la pantalla de la VTY, igual a lo que muestra la terminal, porque es la misma lectura.

Y lee en campos **las pantallas que faltaban**: `show ospf interface` (cada interfaz con el área, el estado, el costo, los vecinos, la MTU que anuncia OSPF al lado de la MTU del dataplane, y si las dos traban la adyacencia), `show isis interface` (los circuitos, los que están sin vecino y si el dataplane está entregando IS-IS al sistema), `show hardware` (las placas que tiene Linux, cuál lleva la ruta por defecto y lo que el dataplane ya tomó) y `show logging` (la configuración de log de cada daemon de enrutamiento). Desde la 0.151.14 también lee `show log` — el registro de lo que pasó en el equipo, con los mismos filtros — y `GetSystem` dice por qué el dataplane y el enrutamiento arrancaron por última vez (`boot`, `operator`, `upgrade` o `unexpected`), para que la interfaz web no tenga que adivinar "se reinició solo". Desde la 0.152.2 sigue el registro en vivo (`WatchEvents`, el `monitor log` de la API), configura los destinos syslog de `system` > `logging` y lee, en `GetSystem`, si cada uno está llegando. `show snmp mib` y la plantilla de Zabbix vienen **como archivo**, ya con el número de empresa del equipo, para importar directamente en el NMS.

`ping`, `traceroute` y `mtr` llegan **línea a línea, mientras corren**, cada respuesta o salto ya en campos y un resumen al final. Valen las mismas reglas de la VTY: la misma dirección, el mismo conteo (hasta 100), el mismo límite de 300 segundos, y el equipo rechaza con las mismas palabras. Si quien llamó desiste a la mitad, el equipo detiene la prueba.

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
