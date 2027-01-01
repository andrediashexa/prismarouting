# Interfaz: la gestión en una VRF propia

Esta página explica cómo la placa de gestión va a una VRF propia y por dónde sale cada servicio del equipo después de eso. El paso a paso completo está en [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X).


:::info
**En pocas palabras:** la placa de gestión entra en una VRF como cualquier interfaz, con sus rutas en el bloque `vrf` del enrutamiento. `system` > `management` > `vrf` le indica al equipo que sus servicios viven ahí. Así la tabla principal lleva la default de los suscriptores, y la gestión sigue accesible por su propio gateway.

:::

# Cómo queda el tráfico

En el diagrama, observe que el equipo pasa a tener dos caminos de salida: el de la gestión y el de los suscriptores.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G["Red de gestión<br/><small>192.0.2.1</small>"]
    subgraph cx["Prisma"]
        M["VRF mgmt (tabla 100)<br/><small>placa enp1s0</small>"]
        T(["<b>Tabla principal</b><br/><small>default de los suscriptores</small>"])
    end
    I["Uplink<br/><small>203.0.113.254</small>"]
    G -- "SSH, API, SNMP, prisma-web:<br/>la respuesta vuelve por la gestión" --> M
    M -- "DNS, NTP, upgrade, traps, logs<br/>salen por las rutas de gestión" --> G
    T -- "tráfico de los suscriptores<br/>e IPFIX por UDP" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T,M prisma
    class G ext
```

# Ejemplo

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

* `vrf mgmt table 100` crea la VRF de Linux `mgmt` en la tabla 100.
* `interface enp1s0` con `vrf 100` pone en ella la placa de gestión.
* El bloque `vrf mgmt` trae las rutas de gestión: las dos default (IPv4 e IPv6) y cualquier otra red de gestión.
* `router static` es solo la tabla principal: aquí, la default de los suscriptores. Una ruta estática de una VRF va en su bloque `vrf <nombre>`, cerrado con `exit` o `exit-vrf`.
* `system` > `management` > `vrf mgmt` le indica al equipo que sus servicios viven en la VRF `mgmt`.


:::warning
**Hágalo con** `commit confirmed 10` y confirme con `commit` después de volver a entrar por la dirección de gestión, por IPv4 y por IPv6. Si la sesión se cae, nadie confirma y el rollback lo deshace todo: la VRF, las reglas y los ajustes del kernel. El equipo vuelve a responder por la tabla principal.

:::

# Por dónde va cada servicio

| Qué | Por dónde va |
|-----|--------------|
| SSH, API, SNMP y prisma-web entrantes, IPv4 e IPv6 | Por la VRF de gestión; la respuesta sigue la conexión |
| DNS, NTP, descarga de `system upgrade`, traps, `system logging`, export del contenedor de log | Por las rutas de gestión, a menos que la tabla principal tenga una ruta específica para el destino |
| IPFIX por UDP generado por el dataplane | Por la tabla principal: VPP lo envía por su cuenta. Un colector detrás de la gestión necesita una ruta específica en la principal, o el export por TCP |

# Qué hace `system` > `management` > `vrf`

**Sin él**, la placa queda en la VRF y el equipo **no** responde por ella: los servicios escuchan en la tabla principal, y el snmpd y el sshd que escuchan en la dirección de gestión ni siquiera levantan.

**Con él**, el equipo:

* activa `tcp_l3mdev_accept`/`udp_l3mdev_accept`, `ip_nonlocal_bind` (IPv4 e IPv6) y `keep_addr_on_down` de IPv6;
* pone dos reglas por familia para su propio tráfico;
* hace esto en el commit y en cada arranque, antes de que levanten el snmpd, el sshd y la API.

Otros puntos:

* `show system management` muestra lo que está configurado y lo que está vigente en el host.
* `no vrf` dentro de `management` devuelve todo a la tabla principal.
* `commit check` rechaza una VRF que la configuración no crea, o sin ninguna interfaz dentro.

## SSH solo en la gestión

Para que SSH responda solo en la gestión, IPv4 e IPv6, liste sus dos direcciones en `ssh listen-address` (desde la 0.152.5), como en `snmp` y en `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`.

Con la gestión en la VRF, el `commit` acepta esas direcciones aunque estén en la VRF, porque `ip_nonlocal_bind` deja que el sshd escuche en ellas. Sin el `vrf` en `management`, las rechaza.

# Placa de gestión que el dataplane no tiene

A partir de la 0.155.19. En una máquina virtual, la placa de gestión suele ser una virtio que Linux guarda junto a las placas que toma el dataplane, como la `enp1s0` con la dirección que el instalador puso en `/etc/network/interfaces.d/prisma-routing`.

* Entra en la VRF de la misma forma, con `interface enp1s0` y `vrf 100`.
* El equipo mueve solo el lado Linux, lleva con él las direcciones y la ruta default del instalador, y pone esa default en la tabla de la VRF como el camino de vuelta.
* Un `commit confirmed` que expira la vuelve a sacar, con la default de vuelta en la tabla principal, y SSH vuelve a responder por ella.
* En una placa de este tipo, el bloque acepta solo `vrf`. Las direcciones, la MTU, la descripción y los protocolos de enrutamiento quedan en Linux, y el `commit check` los rechaza.
* El `commit check` también rechaza un nombre que no tienen ni el dataplane ni Linux, y un `vrf` cuya tabla no crea ningún `vrf <nombre> table <n>`.
* Por el mismo camino, una interfaz de Linux puesta en una VRF a mano pasa a formar parte de la configuración: un `rollback` a una revisión sin ella la saca de la VRF.

# Versiones antiguas

| Hasta | Qué pasaba | Desde |
|-------|------------|-------|
| 0\.152.5 | Justo después de que la placa entrara en la VRF, su dirección IPv6 podía quedar sin respuesta durante más de 20 segundos, a veces hasta que el equipo hablara primero con el gateway: el dataplane descartaba las solicitudes de vecino que llegaban por multicast a una interfaz movida de tabla | 0\.152.6: responde ya a la primera, en esa VRF y en cualquier otra |
| 0\.152.6 | En un equipo ocupado, quitar la VRF (un `commit confirmed` que expiró, por ejemplo) y volver a ponerla podía dejar la default IPv6 de la VRF fuera de Linux hasta que FRR reiniciara: zebra se quedaba con la ruta conectada de la placa inactiva | 0\.152.7: vea abajo |
| 0\.155.18 | El commit con la placa de gestión que el dataplane no tiene pasaba el `commit check` y fallaba al aplicar (`the dataplane does not have it`). Con la gestión en la tabla principal, la default del instalador le ganaba a la de `router static`, y el dataplane quedaba sin default para los suscriptores | 0\.155.19 |

Desde la 0.152.7, el equipo cambia la placa de VRF sin ninguna dirección en ella, espera a que zebra (la parte de FRR que se encarga de las rutas) se ponga al día antes de devolver las direcciones, y solo elimina una VRF después de que zebra la suelte. Vale para la gestión y para la VRF de cualquier cliente. Si zebra tarda más de 10 segundos, el commit sigue y avisa, y `show log` guarda lo que todavía tenía.

# Cómo saber si salió bien

* Vuelva a entrar por la dirección de gestión, por IPv4 y por IPv6, antes de confirmar el `commit confirmed`.
* `show system management` muestra lo que está configurado y lo que está vigente en el host.

# Ver también

* [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) — el paso a paso
* [Interfaz: VRF](/s/wiki-es/doc/interfaz-vrf-PeJiddCJNQ) — la VRF en una interfaz y la VRF de Linux
* [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) — la visión general de estos temas
