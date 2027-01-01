# Gestión en VRF: lo que llega, lo que sale y el arranque

Esta página explica por dónde pasa cada tipo de tráfico del propio equipo después de que la gestión pasa a la VRF, y qué rehace el arranque. Léala antes de poner un colector o un servidor RADIUS detrás de la red de gestión.


:::info
**En pocas palabras:** lo que entra al equipo se responde por el mismo camino. Lo que el equipo origina sale por la gestión, a menos que la tabla principal tenga una ruta específica hacia el destino. La excepción es el IPFIX por UDP, que sale siempre por la tabla principal.

:::

# Lo que llega

El sshd, la API y el snmpd siguen escuchando en la tabla principal. Con `system` > `management` > `vrf`, el equipo activa los ajustes del kernel que hacen que un servicio de la tabla principal pueda:

* atender una conexión que llega por la VRF;
* escuchar en la dirección de gestión, aunque esté en la VRF;
* mantener el IPv6 de la placa cuando ella cambia de tabla.

La respuesta sigue a la conexión. Un servicio que ya estaba en marcha antes del `commit` atiende después de él, sin reinicio.

# Lo que sale

Lo que el propio equipo origina pasa por dos reglas, por familia (IPv4 e IPv6): primero la tabla principal **sin su default**, después la tabla de gestión. Observe en el dibujo que la default de los suscriptores nunca se usa para el tráfico del propio equipo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    P(["<b>Prisma</b><br/><small>origina un paquete</small>"])
    Q{"¿La tabla principal<br/>tiene ruta específica<br/>hacia el destino?"}
    MAIN["Sale por la<br/>tabla principal"]
    MG["Sale por las rutas<br/>de gestión"]
    P -- "consulta la principal,<br/>ignorando la default" --> Q
    Q -- "sí" --> MAIN
    Q -- "no" --> MG
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

| Tráfico | Sale por |
|---------|----------|
| SSH, API, prisma-web, consultas SNMP (entrantes, IPv4 e IPv6) | la gestión: la respuesta sigue a la conexión |
| traps SNMP | la gestión |
| DNS, NTP, descargas de `system upgrade`, RADIUS | la gestión, a menos que la tabla principal tenga ruta específica hacia el servidor |
| `system logging` (el registro de eventos) | la gestión, a menos que la tabla principal tenga la ruta; un destino con `vrf mgmt` va por la VRF de cualquier forma |
| syslog e IPFIX por TCP del contenedor de log | la gestión, a menos que la tabla principal tenga ruta específica hacia el colector; un colector del lado de los suscriptores se alcanza por su ruta en la principal |
| IPFIX por UDP generado por el dataplane | **la tabla principal**, siempre |


:::warning
**El IPFIX por UDP no sigue a la gestión.** El dataplane arma esos paquetes y los envía por su propia tabla de reenvío, sin pasar por las reglas del Linux. Un colector que solo es alcanzable por la red de gestión necesita una ruta específica hacia él en la tabla principal, o el export por TCP. Sin eso, los registros de traducción no llegan al colector.

:::


:::info
**Cuidado con la VRF de un cliente.** Un servicio que escucha en la tabla principal también atiende en una VRF de cliente cuyo lado Linux alcance la dirección del equipo. Téngalo en cuenta si una VRF de cliente tiene ruta hasta la red de gestión.

:::

# Lo que sobrevive a un reinicio

Con la configuración guardada, cada arranque vuelve a poner todo, en este orden:


1. Antes de que arranquen el dataplane, el snmpd, el sshd y la API, el equipo activa los ajustes del kernel y las reglas de su propio tráfico. Estos nombran la tabla 100, no el dispositivo, así que no dependen de que la VRF ya exista.
2. La carga de la configuración crea la VRF `mgmt` y pone la placa en ella.
3. El camino de vuelta de la gestión (la default del instalador) va a la tabla de la VRF, nunca a la principal, donde le ganaría otra vez a la default de los suscriptores.

En una placa solo del Linux, el arranque empieza con la placa como la dejó el instalador: dirección y default en la tabla principal. La carga de la configuración la mueve a la VRF, con sus direcciones y sus defaults. Una placa solo del Linux con `vrf` y nada más no se trata como placa faltante: se aplica en el arranque.

Las mismas reglas y ajustes se vuelven a poner en cada `commit` que cambia `system` > `management`. La VRF de la placa se lee de vuelta desde el Linux: el `show running-config` muestra el `vrf 100`, y el próximo `commit` no toca la placa.

# Ver también

* [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X)
* [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb)
* [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V)
