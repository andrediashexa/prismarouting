# Poner suscriptores PPPoE en el aire, paso a paso

Esta guía lo lleva del puerto de acceso hasta el primer suscriptor marcando PPPoE, autenticado en su RADIUS, con plan de ancho de banda y saliendo por el CGNAT. Es para quien va a poner Prisma Routing en lugar del concentrador PPPoE y quiere un orden para seguir en la consola.

En este papel el equipo es un **BNG** (el concentrador donde los suscriptores se conectan y se autentican). El **RADIUS** es el servidor que verifica usuario y contraseña y dice el plan de cada suscriptor. Cada declaración tiene su línea en [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M). Aquí está solo el camino, en el orden en que se hace.


:::info
**En pocas palabras:** prepare los puertos y el pool del CGNAT, registre los servidores RADIUS, escriba el bloque `pppoe`, aplique y verifique la primera sesión. Son seis páginas cortas, en orden.

:::

# La topología del ejemplo

Observe por dónde entra el suscriptor, por dónde sale y con quién habla el equipo para autenticarlo:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        C["CPE del suscriptor"]
        R[("RADIUS<br/><small>192.0.2.10 y .11</small>")]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "marca PPPoE<br/>enp1s0.100, VLAN 100" --> P
    P -. "verifica usuario y contraseña,<br/>envía la contabilidad" .-> R
    P -- "sale traducido<br/>enp2s0, 198.51.100.2/30" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

Cambie los números del ejemplo por los suyos:

| Qué | En el ejemplo | En su caso |
|-----|---------------|------------|
| Puerto de acceso | `enp1s0`, VLAN 100 (`enp1s0.100`) | la placa que mira hacia la OLT o el switch de acceso |
| Puerto de salida | `enp2s0`, con `198.51.100.2/30` | la placa que mira hacia el upstream |
| Dirección del equipo en cada sesión | `100.64.0.1`  | una dirección del rango de los suscriptores |
| Direcciones de las sesiones | `100.64.0.10` a `100.64.3.250` | lo que el RADIUS no entregue sale de aquí |
| Pool del CGNAT | `100.64.0.0/22` a `203.0.113.0/28` | un `prefix-inside` que cubra las direcciones de las sesiones |
| Servidores RADIUS | `192.0.2.10` y `192.0.2.11` | los suyos  |
| IPv6 (opcional) | WAN de `2001:db8:100::/40`, delegado de `2001:db8:200::/36` | prefijos suyos |

# Antes de empezar

* **Quién puede.** Los bloques `pppoe` y `aaa` son configuración de todo el equipo, no solo de CGNAT. Solo una cuenta `prisma-admin` (o `root`) los cambia. Vea [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4).
* **Lo que necesita tener el RADIUS.** El equipo registrado como cliente (NAS), con el secreto compartido que usted va a escribir al registrar los servidores, y los usuarios con sus contraseñas. La dirección de cada suscriptor puede venir del RADIUS (`Framed-IP-Address`) o del pool del equipo. Las dos conviven.
* **Una limitación de diseño.** Todas las interfaces de acceso quedan en la misma placa física: todas las VLANs de ella que quiera, una etiqueta cada una. QinQ (dos etiquetas) y la alta disponibilidad de las sesiones no existen en esta versión.


:::warning
**Todo cambio en el bloque** `**pppoe**` **tira todas las sesiones PPPoE.** El plano de control (la parte que negocia las sesiones) se reinicia y los CPEs marcan de nuevo. En un equipo ya en producción, haga los cambios del bloque `pppoe` en una ventana de mantenimiento.

Los cambios solo en `aaa` > `radius` (un servidor más, otro modo, otro tiempo) no tiran a nadie. Las excepciones son el primer servidor configurado y el `dynamic-authorization`, que también reinician.

:::

# Guía de páginas

| Paso | Página | Lo que usted hace |
|------|--------|-------------------|
| 1    | [PPPoE 1: puertos y pool del CGNAT](/s/wiki-es/doc/pppoe-1-puertos-y-pool-del-cgnat-fWE6SPGyhR) | Enciende el puerto de acceso y la VLAN, configura la salida y el pool que traduce las sesiones |
| 2    | [PPPoE 2: los servidores RADIUS](/s/wiki-es/doc/pppoe-2-los-servidores-radius-zF3PdB1Gno) | Registra los servidores y elige failover o rotación |
| 3    | [PPPoE 3: el bloque pppoe y el IPv6](/s/wiki-es/doc/pppoe-3-el-bloque-pppoe-y-el-ipv6-wiIoqq0UwK) | Dice dónde atender, qué direcciones dar y, si quiere, activa el IPv6 |
| 4    | [PPPoE 4: plan de ancho de banda, Disconnect y CoA](/s/wiki-es/doc/pppoe-4-plan-de-ancho-de-banda-disconnect-y-coa-CEbDFqcQfR) | Aplica el plan que viene del RADIUS y deja que el RADIUS tire o cambie sesiones |
| 5    | [PPPoE 5: aplicar y ver la primera sesión](/s/wiki-es/doc/pppoe-5-aplicar-y-ver-la-primera-sesion-3fZvlawGK8) | Hace `commit` y `save`, y verifica la primera sesión |
| 6    | [PPPoE 6: quién tenía la dirección](/s/wiki-es/doc/pppoe-6-quien-tenia-la-direccion-E30ns21P8M) | Consulta el historial de sesiones para rastrear a un suscriptor |

# Cómo saber si salió bien

Antes de dar el BNG por listo:

- [ ] `show pppoe summary` dice `control plane` `running` y lista la interfaz de acceso correcta
- [ ] cada servidor RADIUS aparece en el resumen, ninguno `failed`
- [ ] un CPE de prueba aparece en `show pppoe sessions` con dirección y plan, y no se queda en `start`
- [ ] `show pppoe session <id>` muestra tráfico en los dos sentidos
- [ ] `show cgnat subscriber <dirección-de-la-sesión>` muestra bloque y sesiones después de que el CPE navega
- [ ] el RADIUS recibió el Accounting-Start de la sesión de prueba
- [ ] con IPv6: la sesión tiene las líneas `ipv6` y `delegated`, y el CPE navega por IPv6
- [ ] `show pppoe history verify` dice `chain intact`
- [ ] se ejecutó `save`


:::success
Con todos los ítems marcados, el suscriptor marca, se autentica en su RADIUS, recibe el plan, sale a internet con la dirección pública del pool, y cualquier puerto que use se puede rastrear hasta el usuario PPPoE.

:::
