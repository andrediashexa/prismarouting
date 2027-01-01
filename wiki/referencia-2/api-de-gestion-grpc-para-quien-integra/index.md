# API de gestión (gRPC) — para quien integra

Esta página es para quien va a escribir un sistema externo (un NMS, un portal, una automatización) que habla con el equipo. Dice qué ofrece la API, cómo se activa, quién puede llamar a qué y cómo se comporta en una actualización. La configuración paso a paso del lado del equipo está en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).


:::info
**En pocas palabras:** es una API **gRPC** (paquete `prisma.v1`) sobre **TLS mutuo**, solo en la red de gestión, **desactivada por defecto**. No es un segundo sistema de configuración: cada llamada es la propia VTY trabajando, como la cuenta que nombra el certificado del cliente.

:::

# Qué es

**gRPC** es una forma de que un programa llame funciones de otro por la red, con mensajes de formato fijo. **TLS mutuo** significa que los dos lados presentan certificado: el equipo le prueba al cliente quién es, y el cliente le prueba al equipo quién es.

La API **no es un segundo sistema de configuración**. Cada llamada de configuración es la VTY trabajando: el `configure`, las líneas que escribiría un operador, el `commit check`, el `commit`, el `commit confirmed`, el `rollback` y el `save`. Todo lo ejecuta el código de la VTY y como la cuenta que nombra el certificado del cliente. Por eso:

* un rechazo por la API es el rechazo de la VTY, con las mismas palabras;
* un cambio hecho por la API aparece en el `show running-config` del prompt, y en el historial de revisiones a nombre de la cuenta;
* lo que la VTY no le deja hacer a una cuenta, la API tampoco.

| Uso típico | Qué da la API |
|------------|---------------|
| NMS, panel de NOC | Lecturas tipadas (interfaces, pools, suscriptores, BGP, OSPF, IS-IS, BFD, VRRP, transceivers), un flujo de contadores y eventos, 24 horas de historial y el health check estándar de gRPC |
| Portal, interfaz web | La configuración entera leída en campos y escrita como líneas de la VTY en una candidata, con el mismo `commit` del prompt |
| Automatización | Candidata, validación, `commit confirmed` y confirmación; las acciones de sistema (reiniciar, actualizar) para una cuenta autorizada |

# Por dónde pasa la llamada

Observe que el sistema del equipo solo reenvía la conexión: el TLS termina en el servidor de la API, y cada llamada se convierte en la VTY corriendo como la cuenta del certificado.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    C["Su sistema<br/><small>NMS, portal, automatización</small>"]
    subgraph caixa["Prisma"]
        H["Sistema del equipo (host)<br/><small>escucha en la dirección de gestión</small>"]
        S["Servidor de la API<br/><small>contenedor de gestión</small>"]
        V(["<b>VTY</b><br/><small>el mismo código del prompt</small>"])
        D["Dataplane y enrutamiento"]
    end
    C -- "gRPC sobre TLS mutuo<br/>puerto 50051" --> H
    H -- "reenvía la conexión sin abrirla<br/>(por el backplane)" --> S
    S -- "un proceso por cuenta,<br/>ya como la cuenta" --> V
    V -- "aplica y lee" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class V prisma
    class C ext
```

El host escucha en la dirección de gestión y entrega cada conexión, sin abrirla, al servidor que corre en el contenedor de gestión. El TLS termina en el servidor; el host no ve el contenido.

# Páginas de esta parte

| Página | Responde |
|--------|----------|
| [Activar la API: el bloque api y los certificados](/s/wiki-es/doc/activar-la-api-el-bloque-api-y-los-certificados-d6N4voCIc1) | Los comandos del bloque `api` y los archivos de certificado en el equipo |
| [La cuenta del certificado y el root](/s/wiki-es/doc/la-cuenta-del-certificado-y-el-root-i7zxa185oK) | Cómo el certificado se convierte en una cuenta, qué se rechaza y por qué el root queda afuera |
| [Roles: quién puede llamar a qué](/s/wiki-es/doc/roles-quien-puede-llamar-a-que-dI8xnuEN6y) | Lo que cada rol de la VTY permite por la API, y el `WhoAmI` |
| [Los servicios y las lecturas](/s/wiki-es/doc/los-servicios-y-las-lecturas-YT1WWns5SA) | Cada servicio, las lecturas tipadas, el `Show`, la telemetría y la tabla de rutas |
| [Configurar por la API: candidata y commit](/s/wiki-es/doc/configurar-por-la-api-candidata-y-commit-N2IQJBJdD4) | Las llamadas de configuración, las reglas de la candidata y los códigos de rechazo |
| [Límites y compatibilidad del contrato](/s/wiki-es/doc/limites-y-compatibilidad-del-contrato-I9oEcFbkMu) | Tiempos, plazos, concurrencia y cómo evoluciona el contrato |
| [Actualización, reinicio y health check](/s/wiki-es/doc/actualizacion-reinicio-y-health-check-HOUDFLNh4v) | Lo que ve el cliente en una actualización, el health check por servicio y el rastro de lo que hizo la API |

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — activar la API paso a paso, con los certificados
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — los roles y el `operator`, que la API hereda
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — el ciclo de configuración que recorre la API
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — las pantallas que el `Show` reenvía, y el `show log`
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la otra puerta de un NMS, solo de lectura
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — lo que una actualización le hace al equipo
* [Qué se ejecuta en el equipo](/s/wiki-es/doc/que-se-ejecuta-en-el-equipo-CKrjZRwjfW) — el contenedor de gestión y el backplane por donde pasa la API
