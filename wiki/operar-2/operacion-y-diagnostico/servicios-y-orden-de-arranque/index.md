# Servicios y orden de arranque

Esta página muestra los servicios del equipo, el orden en que arrancan y cómo ver cada uno. Forma parte de [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I).


:::info
**En pocas palabras:** desde la 0.117.0, el dataplane (la parte que reenvía los paquetes) y el enrutamiento corren en **contenedores**, entornos aislados dentro del Linux del equipo. En el arranque, primero viene el ajuste de la máquina, después los contenedores, después la configuración guardada, y por último el autotest en la consola.

:::

# Contenedores en lugar de las units antiguas

El equipo instalado habilita `prisma-routing-containers.service` y deshabilita `vpp.service` y `frr.service`. Los tres no pueden correr juntos, porque se disputan los mismos sockets, las mismas hugepages y la misma placa.

# El orden de arranque

Observe en el dibujo quién debe estar listo antes de quién, y el vigilante que actúa solo cuando el dataplane se rinde.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    T["prisma-routing-tune<br/><small>isolcpus, hugepages,<br/>bind de la placa</small>"]
    C(["<b>prisma-routing-containers</b><br/><small>vpp + frr en contenedores</small>"])
    H["prisma-routing.service<br/><small>aplica la config guardada</small>"]
    S["prisma-routing-selftest<br/><small>informe en la consola</small>"]
    W["card-watch.timer<br/><small>cada 5 s</small>"]
    T -- "ajusta la máquina antes" --> C
    C -- "el dataplane ya<br/>acepta comandos" --> H
    H -- "después verifica<br/>e informa" --> S
    W -. "si el dataplane se rinde,<br/>anota el motivo y<br/>devuelve la placa" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class C prisma
```

# Los servicios

| Servicio | Función |
|----------|---------|
| `prisma-routing-tune` | ajuste de arranque (isolcpus, hugepages). Corre en **todo** arranque, sin centinela, y otra vez en cada `system dataplane restart` |
| `prisma-routing-containers` | levanta como contenedores el dataplane, el enrutamiento, el plano de gestión (la VTY), el exportador de los registros de CGNAT y, con PPPoE configurado, el plano de control de PPPoE |
| `prisma-routing-doors` | ejecuta en el host lo que pide la VTY (cuentas, sshd, SNMP, reboot), solo en las formas que conoce; cada pedido se vuelve una línea en el journal. Los cambios son de root; la actualización, el reboot, el apagado y el reinicio del dataplane también de quien tiene `operator`; las preguntas que solo leen, de cualquier cuenta |
| `prisma-routing-card-watch.timer` | cada 5 segundos: devuelve la configuración a un dataplane que Docker levantó de nuevo después de una caída, y detecta un dataplane que Docker dejó de reiniciar, anota el motivo y devuelve la placa al kernel |
| `prisma-routing-backplane` | la red interna propia de los contenedores, en una VRF separada, que no se filtra a la tabla principal |
| `prisma-routing.service` | aplica la configuración guardada (`prismash --load`) |
| `prisma-routing-selftest` | verifica e informa en la consola |

El ajuste corre en todo arranque justamente para que se respete un cambio en `tune.env` o un cambio de NIC.

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [Servicios: los contenedores y la VTY](/s/wiki-es/doc/servicios-los-contenedores-y-la-vty-1EXdVY8z1S) | Qué contenedores deben estar en marcha, dónde corre la VTY y qué hace la unit antes de levantarlos |
| [Servicios: cuando el dataplane se rinde o tarda](/s/wiki-es/doc/servicios-cuando-el-dataplane-se-rinde-o-tarda-jEFAaaLR5K) | El vigilante de placas, el archivo del motivo y la espera de hasta 60 s en el arranque |
| [Servicios: volver a las units sin contenedores](/s/wiki-es/doc/servicios-volver-a-las-units-sin-contenedores-atPOWk0MfV) | Los dos comandos que quitan los contenedores |
| [Autotest: las colas de recepción](/s/wiki-es/doc/autotest-las-colas-de-recepcion-V36mFmAtER) | La línea `rx queues`: cuántas colas abrió realmente la placa |
| [Autotest: ¿el ajuste de arranque está vigente?](/s/wiki-es/doc/autotest-el-ajuste-de-arranque-esta-vigente-o5cfqdPRtM) | Las respuestas del autotest para cada regla de ajuste del kernel |

# Cómo saber si salió bien

```
docker ps --format "{{.Names}} {{.Status}}"
```

En un equipo sano, todos aparecen `Up`:

| Contenedor | Qué es |
|------------|--------|
| `prisma-routing_vpp_1` | el dataplane |
| `prisma-routing_frr_1` | el enrutamiento |
| `prisma-routing_mgmt_1` | la VTY |
| `prisma-routing_logger_1` | el exportador de los registros de CGNAT por TCP, syslog y UDP |
| `prisma-routing_bng_1` | solo con PPPoE configurado |

Sin el `logger`, el equipo sigue registrando: el propio dataplane vuelve a enviar los registros, y `show cgnat logging` dice quién los está enviando.

# Ver también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): la página que reúne este tema
