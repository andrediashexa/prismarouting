# Lo que conviene graficar

Esta página lista las métricas que anticipan problemas y merecen un gráfico o una alarma en la NMS, y los comandos que muestran lo mismo por la VTY.


:::info
**En pocas palabras:** vigile primero a los suscriptores cerca de llenar el bloque, los puertos rechazados, la ocupación de los pools y los registros de conexión perdidos. Para una respuesta inmediata, sin NMS, use `show cgnat ...` y `show interface utilization`.

:::

# Las métricas

## CGNAT

| Métrica | Por qué |
|---------|---------|
| suscriptores al 90% del bloque (`prSubscribersNearFull`) | es la alarma anticipada; cuando llega al 100% el cliente ya llamó |
| puerto rechazado (`prPortRefusals`) | cualquier subida es un suscriptor que no logra abrir una conexión |
| ocupación del pool (`prPoolUtilisation`) por encima del 80% | el pool se está quedando sin bloques para entregar |
| suscriptores del pool (`prPoolSubscribers`) cerca de `prPoolGuaranteed` | el pool está cerca de lo que puede garantizar |
| `prSessionsFit` cerca de cero | las sesiones nuevas se van a rechazar por falta de memoria |
| el menor `prWorkerBlocksFree` cerca de cero | la porción de un worker va a empezar a rechazar suscriptores, con bloques de sobra en los otros |

## Registros de conexión (log)

| Métrica | Por qué |
|---------|---------|
| transporte activado y **no conectado** (`prLogTransportConnected`) | los registros de conexión están yendo al archivo de spill (el archivo local de espera) |
| registros perdidos (`prLogTransportDropped`, `prLogIpfixDropped`) en aumento | es un hueco en el log de retención |

## El equipo, el HA y los puertos

| Métrica | Por qué |
|---------|---------|
| `prSystemDataplaneCurrent` falso | una actualización esperando reinicio |
| `prVrrpState` cambiando | hubo un cambio de rol en el HA |
| `prBundleActiveMembers` menor que `prBundleMembers` | el bundle está funcionando con menos patas de las que tiene |
| los paquetes por segundo de un puerto (`prInterfacePpsIn`, `prInterfacePpsOut`) suben sin que suban los bits | así se ve un ataque de paquetes pequeños: llena la tarjeta o un worker con poco tráfico |
| bytes entre los procesadores (`prProcessorLinkSent`) altos | la tarjeta está en un procesador y el worker o la memoria en el otro |
| paquetes no reenviados (`prPacketsDropped`) | una subida repentina suele ser un cambio de configuración o de ruta; `prDropTable` dice el motivo |

## PPPoE y RADIUS

| Métrica | Por qué |
|---------|---------|
| `prRadiusRefused` en aumento | el BNG está enviando accounting que el equipo no acepta |
| sesiones PPPoE activas (`prBngSessionsActive`) cayendo de golpe | un enlace de acceso, el plano de control, o el RADIUS rechazando a los suscriptores que vuelven |
| Access-Request sin respuesta (`prBngRadiusAuthTimeouts`) en aumento | el servidor RADIUS, el camino hasta él, o un secreto diferente |
| `prBngRadiusState` en `failed` | el servidor se está saltando; sin ningún servidor vivo, nadie entra |
| `prBngShaperDroppedBoxBuffers` en aumento | suscriptores perdiendo paquetes que cabían en el plan: las colas ocupan todos los buffers que el equipo les reserva |

# Lo mismo por la VTY, sin NMS

```
show cgnat top                              quién está más cerca de llenar el bloque
show cgnat pool                             cuántos están cerca del final, por rango de uso
show cgnat drops                            lo que no pasó, y por qué
show cgnat memory                           cuántas sesiones caben todavía en la memoria del CGNAT
show interface utilization <nombre>         cuánto está pasando por el puerto, ahora
```

## ¿El enlace está lleno? `show interface utilization`

`show interface utilization` muestrea los contadores del dataplane varias veces y muestra la tasa en bit/s de cada puerto, recibiendo y transmitiendo, con un pequeño gráfico de barras de las muestras de esa ejecución.

* Por defecto son 5 muestras cada 2 segundos.
* `interval <segundos>` (0,1 a 60) y `count <n>` (1 a 120) lo cambian.
* El nombre del puerto al final lo limita a uno solo:

```
show interface utilization interval 1 count 30 enp2s0
```

Cómo leerlo:

* Donde el dataplane informa la velocidad del enlace, las barras y el porcentaje son de la tasa de línea de ese puerto.
* Donde no la informa (toda interfaz virtual), las barras se escalan por la muestra más alta de la ejecución, y el pie lo indica en lugar de inventar un porcentaje.
* Ctrl-C termina el muestreo antes del final y muestra lo que ya se midió.

Es la respuesta a *"¿el enlace está lleno?"* sin esperar a que el gráfico de la NMS cierre el intervalo. Pero no guarda historial entre una ejecución y otra: el historial es trabajo de la NMS.

# Ver también

* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la visión general
* [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB) — qué significa cada objeto
* [Zabbix y lo que el agente no sirve](/s/wiki-es/doc/zabbix-y-lo-que-el-agente-no-sirve-081gUFoyGJ) — la plantilla que ya vigila esto
