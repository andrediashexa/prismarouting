# Qué se ejecuta en el equipo

Esta página describe las partes de un equipo instalado: los contenedores, la red interna entre ellos, el servicio del sistema que ejecuta lo que pide la VTY, y el kernel. Para quien necesita saber dónde está algo antes de diagnosticar, o quiere entender qué toca realmente un comando de la VTY.


:::info
**En pocas palabras:** el dataplane, el enrutamiento, la VTY y el envío de registros corren cada uno en un **contenedor** (un entorno aislado, con límites propios); el PPPoE corre en un quinto, solo cuando está configurado. La VTY no toca el sistema directamente: le **pide** a un servicio del sistema, que solo acepta una lista cerrada de acciones.

:::

# El diagrama

Observe que el inicio de sesión entra por el sistema del equipo, pero la sesión corre en el contenedor de gestión. Desde ahí, la VTY habla directo con el dataplane y el enrutamiento, y le pide al sistema lo que solo él puede hacer.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    L["Usted<br/><small>consola o SSH</small>"]
    subgraph caixa["Prisma"]
        B["Sistema del equipo (host)"]
        M(["<b>Plano de gestión</b><br/><small>VTY prismash</small>"])
        P["Servicio de puertas<br/><small>prisma-routing-doors</small>"]
        D["Dataplane<br/><small>VPP y el CGNAT</small>"]
        R["Enrutamiento<br/><small>FRR</small>"]
    end
    L -- "inicia sesión" --> B
    B -- "abre la sesión de la VTY<br/>como su cuenta" --> M
    M -- "configura y lee" --> D
    M -- "configura y lee" --> R
    M -- "pide cuentas, SSH, SNMP, reboot..." --> P
    P -- "ejecuta en el sistema" --> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class M prisma
```

# Desde cuándo

* Desde la versión 0.117, el dataplane y el enrutamiento corren como contenedores.
* Desde la 0.138, la VTY corre en un tercero.
* Desde la 0.149, los registros que van al colector salen de un cuarto.

Los cuatro se inician juntos, en cada arranque, mediante el servicio `prisma-routing-containers`. Un quinto, el del PPPoE, solo arranca cuando la configuración tiene PPPoE.

# Páginas de esta parte

| Página | Responde |
|--------|----------|
| [Dataplane, enrutamiento y gestión: los contenedores principales](/s/wiki-es/doc/dataplane-enrutamiento-y-gestion-los-contenedores-principales-vFMHiqjNfT) | Qué guarda cada uno, qué red usa, qué comparte con el sistema y qué pasa cuando se detiene |
| [Registros y PPPoE: los contenedores auxiliares](/s/wiki-es/doc/registros-y-pppoe-los-contenedores-auxiliares-27wEhE7GrQ) | El contenedor que envía los registros al colector y el del PPPoE |
| [El backplane: la red interna 128.0.0.0/8](/s/wiki-es/doc/el-backplane-la-red-interna-1280008-KQBMWYNPJv) | Cómo hablan los contenedores con el sistema, y por qué eso queda en una VRF |
| [El servicio de puertas del sistema](/s/wiki-es/doc/el-servicio-de-puertas-del-sistema-cQOAqRFieg) | Lo que la VTY le pide al sistema, quién puede pedirlo y dónde queda el registro |
| [start shell y cuando la gestión no está en servicio](/s/wiki-es/doc/start-shell-y-cuando-la-gestion-no-esta-en-servicio-tl8G1tcnO2) | Dónde cae el shell, adónde va el inicio de sesión si el contenedor cae, y cómo volver a las unidades de systemd |
| [El kernel del equipo](/s/wiki-es/doc/el-kernel-del-equipo-3lpNceuQ0Z) | De dónde viene el kernel, qué queda afuera y cómo se actualiza |

# Ver también

* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — dónde cae cada cuenta y qué alcanza cada rol
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — los comandos que ejecuta el servicio de puertas
* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) — el medio de instalación que trae el kernel
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — lo que trae y lo que no trae el paquete de actualización
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — el autotest de arranque
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — el servidor de la API del lado de quien integra
