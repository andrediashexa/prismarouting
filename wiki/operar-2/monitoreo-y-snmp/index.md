# Monitoreo y SNMP

Esta página muestra qué ve su NMS de este CGNAT y cómo activar el agente SNMP para que aparezca la parte más útil. Es para quien se encarga de Zabbix, LibreNMS o equivalentes.


:::info
**En pocas palabras:** active el agente con `snmp enabled yes`, indique en qué dirección atiende (`snmp listen-address`) y cree una comunidad v2c o un usuario v3. El agente es de **solo lectura**, responde solo en v2c y v3, y queda en silencio si el dataplane se detiene, en lugar de mostrar números viejos.

:::

Todo proveedor ya tiene una **NMS** (el sistema de monitoreo de red, como Zabbix o LibreNMS), y es donde alguien realmente mira. Un CGNAT cuya única observabilidad es alguien conectado al propio equipo es un CGNAT que nadie supervisa hasta que el cliente llama.

# Activar el agente


1. Configure el agente:

   ```
   configure
    snmp enabled yes
    snmp listen-address 10.0.0.1
    snmp port 161
    snmp enterprise-number 65535
    snmp community <comunidade-somente-leitura>
    snmp-user nms
     auth sha <passphrase>
     priv aes <passphrase>
     exit
    commit
    exit
   save
   ```
2. Revise qué hace cada línea:

| Línea | Qué hace por usted | Si se omite |
|-------|--------------------|-------------|
| `snmp enabled yes` | activa el agente   | el agente queda desactivado, que es lo predeterminado |
| `snmp listen-address` | las direcciones en las que atiende el agente, una o más, IPv4 e IPv6, separadas por espacio | el agente escucha solo en `127.0.0.1`, y ninguna NMS externa lo alcanza |
| `snmp port` | el puerto UDP      | `161`       |
| `snmp enterprise-number` | el número bajo el cual se sirve la MIB de Prisma | vale el número del producto |
| `snmp community` | una comunidad SNMPv2c, de solo lectura | solo consulta el v3 |
| `snmp-user` | un usuario SNMPv3, con `auth <sha\|md5>` y `priv <aes\|des>` | solo consulta el v2c |

Cualquiera de estas líneas vuelve a lo predeterminado con `no` delante. `no snmp enterprise-number` vuelve al número del producto; `no snmp listen-address` vuelve a `127.0.0.1` (a partir de la versión 0.143.2).

El usuario v3 se crea con acceso de solo lectura y exige autenticación **y** privacidad: configure las dos líneas, `auth` y `priv`. El `commit` también funciona dentro del bloque `snmp-user`, sin necesidad de salir de él.


:::info
El `commit` rechaza un agente activado sin ninguna comunidad y sin ningún usuario v3: sería un agente que nadie puede consultar. Si el agente no arranca con la configuración nueva, el equipo restaura la anterior y lo dice en el `commit`. Detalles en [El agente SNMP: versiones, acceso y seguridad](/s/wiki-es/doc/el-agente-snmp-versiones-acceso-y-seguridad-oNwbXooHC0).

:::

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [El agente SNMP: versiones, acceso y seguridad](/s/wiki-es/doc/el-agente-snmp-versiones-acceso-y-seguridad-oNwbXooHC0) | v1 rechazado, quién lee la configuración, solo lectura y el silencio cuando el dataplane se detiene |
| [Avisos: el equipo informa cuando algo cambia](/s/wiki-es/doc/avisos-el-equipo-informa-cuando-algo-cambia-gsUB1iDnQ4) | traps e informs, la lista de avisos y el BFD |
| [Lo que conviene graficar](/s/wiki-es/doc/lo-que-conviene-graficar-vqMk5DOktz) | las métricas que anticipan problemas, y lo mismo por la VTY |
| [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB) | los objetos del CGNAT, de los registros de conexión y del equipo |
| [Las MIB estándar que sirve el equipo](/s/wiki-es/doc/las-mib-estandar-que-sirve-el-equipo-pZQcWemY1f) | el equipo, los puertos, BGP, OSPF e IS-IS, NAT, VRRP, LACP, IP-MIB y sensores |
| [Zabbix y lo que el agente no sirve](/s/wiki-es/doc/zabbix-y-lo-que-el-agente-no-sirve-081gUFoyGJ) | la plantilla de Zabbix y la lista de lo que no se sirve |

# Cómo saber si salió bien

Desde la propia NMS, o desde cualquier máquina que alcance el `listen-address`:

```sh
snmpget -v2c -c <comunidade> <endereço> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <endereço> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
El agente respondiendo los timeouts de la RFC 4008 confirma que está funcionando. Los contadores de la MIB de Prisma, bajo `.1.3.6.1.4.1.67033.1`, muestran el CGNAT desde donde alguien mira.

:::

## Si el agente no responde

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| Ninguna respuesta desde fuera | `listen-address` ausente (solo `127.0.0.1`) o inalcanzable para la NMS | verifique que el `listen-address` sea una dirección que la NMS alcanza |
| Ninguna respuesta, dirección correcta | dataplane detenido: el silencio es intencional | verifique el dataplane con `show version` |
| Ninguna respuesta con la comunidad correcta | consulta en SNMPv1 | use v2c o v3 |

# Ver también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — los mismos números por la VTY
* [Cuando el bloque de un suscriptor se llena](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — qué hacer cuando `.4.0` y `.5.0` suben
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la referencia de los comandos `snmp`
* [Timeouts y los mínimos de las RFC](/s/wiki-es/doc/timeouts-y-los-pisos-de-las-rfc-IgDiScQthb) — los valores que expone la RFC 4008
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — lecturas tipadas, telemetría y health check para una NMS
