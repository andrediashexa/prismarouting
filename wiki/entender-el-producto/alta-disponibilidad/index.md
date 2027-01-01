# Alta disponibilidad

Esta página explica qué pasa cuando el equipo cae, cómo funciona el par activo/standby, qué preserva la conmutación y qué corta. Para quien está diseñando redundancia.


:::info
**El activo/standby está implementado.** Dos equipos sostienen una dirección de servicio entre ellos con **VRRP** (RFC 5798) **en la interfaz del dataplane**. VRRP es el protocolo con el que dos equipos acuerdan cuál de ellos responde por una dirección de gateway; si el activo desaparece, el otro asume la dirección. La verificación de aceptación (dos instancias, tres formas de perder el activo) pasa entera.

**Lo que sigue sin existir es la sincronización de sesiones.** Las conexiones en curso se caen en el failover, como se caen en cualquier NAT. Lo que no cambia es la dirección pública y el bloque de puertos del suscriptor.

:::

# El par en un diagrama

Observe que los suscriptores y el tránsito apuntan a direcciones **virtuales**, que ninguno de los dos equipos tiene como dirección propia. El que está activo responde por ellas; el otro espera.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        SUB["Suscriptores<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Par activo/standby"]
        A(["<b>Prisma A</b><br/><small>activo, prioridad 200</small>"])
        B["Prisma B<br/><small>standby, prioridad 100</small>"]
    end
    subgraph inet["Internet"]
        T["Tránsito"]
    end
    SUB -- "envía a la dirección virtual" --> A
    A -- "tráfico traducido" --> T
    T -- "vuelve por la dirección virtual pública" --> A
    A -. "anuncio VRRP cada segundo" .-> B
    B -. "si A cae, asume las direcciones virtuales<br/>con la misma dirección pública y bloque" .-> SUB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class A prisma
```

# Lo que el modo determinístico da gratis

En un CGNAT convencional, el mapeo suscriptor → (IP pública, puerto) es resultado de una asignación dinámica. Existe **solo** en la tabla del equipo que lo creó. Un standby no sabe nada, y un failover cambia la dirección pública de todos.

En el determinístico, el mapeo sale de una fórmula sobre la configuración del pool. El equipo standby, con la misma configuración, llega al mismo resultado sin intercambiar ningún mensaje con el activo.

| Después del failover | NAT convencional | CGNAT determinístico |
|----------------------|------------------|----------------------|
| IP pública del suscriptor | Cambia           | **No cambia**        |
| Bloque de puertos    | Cambia           | **No cambia**        |
| Conexiones en curso  | Se caen          | Se caen              |
| Conexiones nuevas    | Necesitan una asignación nueva | Funcionan de inmediato |
| Estado a sincronizar para lo anterior | La tabla entera  | **Ninguno**          |

La línea que importa: las conexiones en curso se caen en los dos casos, pero en el determinístico se restablecen **en la misma dirección pública**. Para el suscriptor, "se cayó y volvió" es muy distinto de "se cayó, volvió y ahora mi IP es otra". Lo segundo rompe todo lo que dependía de la dirección.

Esto no es HA. Es el piso desde el que parte la HA, y ya es más alto que lo habitual.


:::warning
**Esto vale para pools determinísticos.** Un pool BPA (`mode bpa`) asigna bloques bajo demanda, y el equipo que asume no sabe qué asignó el otro. En él, la conmutación se comporta como la columna del NAT convencional: el suscriptor vuelve con otro bloque, y posiblemente con otra dirección pública.

:::

# Lo que todavía falta

Preservar las conexiones en curso exige sincronizar la tabla de sesiones, porque el camino de vuelta necesita el **puerto privado**, y ninguna fórmula lo produce.

| Diseño | Costo | Qué preserva |
|--------|-------|--------------|
| Activo/standby sin sincronización (lo que existe) | \~cero | Dirección pública y bloque; las conexiones se caen |
| Sincronización de sesiones por multicast | Alto: cada creación y eliminación de sesión se vuelve un mensaje | Conexiones en curso |
| Activo/activo con particionamiento de suscriptores | Medio | La mitad del tráfico no se ve afectada por una falla |

La sincronización de sesiones es lo único que preserva las conexiones, y lo más caro. En un equipo de 200 mil suscriptores con cientos de sesiones cada uno, replicar cada creación y eliminación es un flujo de plano de control comparable al propio log.

El **modo dinámico (BPA)** agrega un requisito: la asignación de bloques tendría que coordinarse, o los dos equipos asignarían bloques diferentes al mismo suscriptor. Nada de eso existe hoy.


:::warning
**La igualdad de configuración no se puede omitir.** En el modo determinístico, dos equipos con configuración diferente fallan **en silencio**: el failover empieza a mapear suscriptores a bloques equivocados sin error visible, y los logs de los dos equipos parecen perfectamente sanos. La igualdad de configuración es un requisito, no una comodidad.

:::

# Páginas de esta parte

| Página | Responde |
|--------|----------|
| [Par VRRP: cómo funciona el enrutador virtual](/s/wiki-es/doc/par-vrrp-como-funciona-el-enrutador-virtual-ZbSGmOjg3E) | La configuración del par, por qué VRRP corre en el dataplane y la MAC virtual |
| [Par VRRP: IPv6, track, ping y cambios](/s/wiki-es/doc/par-vrrp-ipv6-track-ping-y-cambios-JUokzQxyae) | IPv6/NAT64, `track`, por qué la dirección virtual no responde ping, la preempción y el costo de cambiar un enrutador |
| [Qué mide la prueba de aceptación](/s/wiki-es/doc/que-mide-la-prueba-de-aceptacion-3TtCvWvWSc) | Las fallas probadas, cuánto tarda la conmutación y lo que no se midió |
| [Verificar si los dos equipos concuerdan](/s/wiki-es/doc/verificar-si-los-dos-equipos-concuerdan-cdde8KIZzk) | El `peer.conf`, el `show cgnat ha` y el rechazo `commit diverge` |
| [Qué campos deben ser iguales en los dos equipos](/s/wiki-es/doc/que-campos-deben-ser-iguales-en-los-dos-equipos-hi3ypLVyqe) | Los campos de mapeo, los que pueden diferir y lo que la verificación nunca afirma |
| [Operar el par en el día a día](/s/wiki-es/doc/operar-el-par-en-el-dia-a-dia-LekXcldPXZ) | Los cuidados de rutina: copiar el `peer.conf`, verificar, monitorear la dirección correcta |

# Ver también

* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc) — los pasos, en orden, con lo que hay que verificar en cada uno
* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — por qué la fórmula no necesita sincronización
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) — el otro lugar donde importa la configuración idéntica
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — *Hacer mantenimiento en un equipo que forma par*
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — el rechazo `commit diverge` completo
* [Prisma Routing — visión general](/s/wiki-es/doc/prisma-routing-vision-general-ehYILTAs3q) — el estado de cada componente
