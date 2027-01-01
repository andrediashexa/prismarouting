# IPsec: sucursal detrás de NAT, con DHCP y renovación

Esta página muestra cómo armar el túnel cuando la sucursal está detrás de NAT o recibe la dirección por DHCP, y qué hace el equipo por sí solo para mantener el túnel arriba: renovar las claves, detectar un par muerto y aceptar un par que se reinició.


:::info
**En pocas palabras:** la sucursal tiene `tunnel destination` e inicia; la casa matriz deja fuera `tunnel destination` y acepta a quien se autentique, venga de donde venga. Con varios túneles así, cada uno necesita su `remote-id`.

:::

# Sucursal detrás de NAT o con dirección dinámica

El diagrama muestra quién inicia y cómo la casa matriz encuentra a la sucursal incluso cuando el NAT cambia de puerto o de dirección.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Sucursal Prisma</b><br/><small>tiene tunnel destination</small>"])
    N["NAT delante de la sucursal<br/><small>puede cambiar de puerto<br/>o de dirección</small>"]
    M(["<b>Casa matriz Prisma</b><br/><small>sin tunnel destination</small>"])
    F -- "inicia el IKE y envía<br/>keepalive cada 10 s" --> N
    N -- "llega desde 192.0.2.3:23391" --> M
    M -- "acepta a quien se autentica,<br/>elige el túnel por el remote-id<br/>y responde adonde indica el NAT" --> N
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,M prisma
```

* **La casa matriz deja fuera** `**tunnel destination**`**.** El túnel acepta al par que se autentique, venga de donde venga, y sigue al par cuando su NAT cambia de puerto o cuando su línea cambia de dirección.
* **Con varios túneles así en el mismo** `**tunnel source**`**, cada uno necesita su** `**tunnel ipsec remote-id**`: es por la identidad que el equipo elige el túnel.
* **La sucursal es la que tiene** `**tunnel destination**`**.** Ella inicia, y su NAT queda abierto por los keepalives que el equipo envía cada 10 segundos.


:::info
Medido en laboratorio, con la sucursal detrás de un NAT que cambió primero de puerto y después de dirección: la casa matriz siguió a la sucursal en los dos casos sin que nadie tocara nada. Tardó 12 segundos después del cambio de puerto y 45 segundos después del cambio de dirección: el tiempo hasta los siguientes mensajes del IKE de la sucursal.

:::

# La sucursal con dirección por DHCP

En la sucursal, `tunnel source <interface>` hace que el origen sea la dirección que tenga esa interfaz. Cuando la concesión cambia la dirección, el equipo:


1. reescribe la configuración del IKE con la dirección nueva;
2. cierra la SA del IKE;
3. negocia de nuevo desde la dirección nueva.

La casa matriz, sin `tunnel destination`, acepta a la sucursal venga de donde venga. Medido en laboratorio: el tráfico volvió de 9,5 a 11 segundos después de que cambió la dirección.


:::warning
**Sin** `**tunnel ipsec local-id**`**, la identidad de la sucursal es su dirección, y cambia con ella.** En la casa matriz, deje fuera `remote-id` o dele a la sucursal un `local-id` fijo.

:::

# Renovación, par muerto y reinicio

| Situación | Qué hace el equipo |
|-----------|--------------------|
| renovación de las claves | las SA se renuevan solas (`ike-lifetime`, `sa-lifetime`). Medido con renovaciones cada 30 segundos, en los dos sentidos: como máximo 3 de 600 pings perdidos |
| par que dejó de responder | con `dpd 10`, se da por muerto en unos 20 a 35 segundos. Con `tunnel destination`, el equipo reintenta sin parar hasta que el par vuelve; medido, el túnel volvió 4 segundos después del camino |
| par que se reinicia y negocia de nuevo | se acepta en el acto: la SA vieja se descarta |

# Próximo paso

[IPsec: pantallas, monitoreo y rechazos](/s/wiki-es/doc/ipsec-pantallas-monitoreo-y-rechazos-qnQuBSqaNY)
