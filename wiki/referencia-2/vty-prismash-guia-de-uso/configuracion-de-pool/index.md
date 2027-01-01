# Configuración de pool

Esta es la referencia de los campos de un pool de CGNAT: el argumento, el rango, el valor por defecto y si el cambio corta sesiones. Es para quien está creando un pool o modificando uno que ya lleva suscriptores.


:::info
**En pocas palabras:** un pool dice qué suscriptores salen por qué direcciones públicas, en bloques de puertos. Antes de cambiar cualquier campo, vea en la tabla de abajo si **reconstruye el pool** (todas las sesiones se caen) o si **se aplica en caliente** (nadie se cae).

:::


:::info
¿Busca **cómo hacer una tarea** (abrir un puerto, limitar un host, ampliar el pool)? Empiece por las [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY). Esta página es la referencia campo por campo.

:::

# Los conceptos, en palabras simples

* **Pool** es la regla de traducción: de un lado las direcciones privadas de los suscriptores (`prefix-inside`), del otro las direcciones públicas por donde salen (`prefix-outside`).
* **Bloque de puertos** es un rango continuo de puertos de una dirección pública, entregado entero a un suscriptor. Es como darle a cada vecino de un edificio un conjunto de buzones numerados, en lugar de anotar cada carta.
* **BPA** (*Bulk Port Allocation*) entrega los bloques **bajo demanda**: cuando el suscriptor lo necesita, recibe un bloque libre, y cada entrega queda registrada. El registro es la prueba de quién usó un puerto.
* **Determinístico** **calcula** el bloque con una fórmula a partir de la definición del pool. No hay registro de asignación: al suscriptor se lo encuentra por la configuración que estaba en vigor.

El valor por defecto del equipo es `mode deterministic`; Prisma recomienda el **BPA**. En un pool BPA, configure la exportación del registro ([Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5)). La comparación completa está en [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl).

Observe en el dibujo el camino de un paquete por el pool: el destino en bypass sale sin traducción; el resto sale por la dirección pública, dentro del bloque del suscriptor.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        A["Suscriptor<br/><small>100.64.0.10</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial</small>"])
    subgraph inet["Internet"]
        B["Destino en bypass<br/><small>198.51.100.0/24</small>"]
        S["Cualquier otro destino"]
    end
    C[("Colector de logs")]
    A -- "paquete con dirección privada" --> P
    P -- "sale sin traducción,<br/>sin asignar nada" --> B
    P -- "sale como 203.0.113.5<br/>usando el bloque 1024–1535" --> S
    P -. "BPA: un registro<br/>por bloque entregado" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Ejemplo: un pool tal como lo graba el equipo

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
```


1. `pool residencial` crea el pool y entra en él. El nombre tiene hasta 63 caracteres.
2. `prefix-inside` dice quiénes son los suscriptores.
3. `prefix-outside` dice por qué direcciones públicas salen.
4. `block-size 512` le da a cada bloque 512 puertos.
5. `policy interleaved` reparte a los vecinos por direcciones públicas diferentes.
6. `mode deterministic` calcula el bloque de cada suscriptor con la fórmula (el valor por defecto).

`commit` funciona desde dentro del pool, y después de él usted sigue en el pool. El prompt se vuelve `prisma# [edit nat / cgnat / pool residencial] ` — nombra el pool y los niveles en los que está. `exit` vuelve a `cgnat`; `top` va directo a la raíz. La página [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) explica los niveles.

Cambiar un pool exige la capacidad de CGNAT: una cuenta `cgnat-operator` o de administrador.

# La división que importa antes que nada

Algunos campos **reconstruyen el pool**: todas sus sesiones mueren en el instante de la aplicación. Otros se aplican **en caliente**, en un pool que está llevando tráfico.

| Reconstruyen el pool — cortan todas las sesiones | Se aplican en caliente — sin impacto en las sesiones |
|--------------------------------------------------|------------------------------------------------------|
| `inside`                                         | `timeout ...`                                        |
| `outside`                                        | `max-blocks`                                         |
| `reserve`                                        | `block-stride`                                       |
| `block-size`                                     | `bypass ...`                                         |
| `ports`                                          | `utilisation-alarm`                                  |
| `policy`                                         | `max-sessions`                                       |
| `mode`                                           | `max-session-rate`                                   |
| `vrf`                                            | `tcp-mss`                                            |
| `outside-vrf`                                    | `filter`                                             |
|                                                  | `alg ...`                                            |
|                                                  | `forward ...`                                        |
|                                                  | `initial-allocation`                                 |

(`inside` y `outside` aquí son los prefijos del pool, que hoy se escriben `prefix-inside` y `prefix-outside`.)

**La regla detrás:** los de la izquierda cambian el **mapeo** — qué dirección pública y qué bloque de puertos recibe cada suscriptor. Si cambió el mapeo, toda sesión existente quedó inválida. Esos cambios exigen `commit remap`.

Equivocarse en esa clasificación es malo en los dos sentidos. Un campo de mapeo tratado como en caliente nunca llega al dataplane. Un campo en caliente tratado como mapeo **desconecta la base entera de suscriptores para apagar un ALG**.


:::warning
**Cuidado con** `**prefix-inside**` **y** `**prefix-outside**`**.** Cambiar cualquiera de los dos reconstruye el pool y termina todas sus sesiones, en los dos modos.

En un pool `mode deterministic` el costo es mayor. El mapeo es **aritmético, no una tabla**: la dirección pública y el bloque de puertos de un suscriptor se *calculan* a partir de la definición del pool. Entonces **cambiar la definición cambia la función**. Agregar un prefijo público mueve a **todos** los suscriptores en ese instante.

Nada se corrompe, y las respuestas pasadas siguen pudiendo resolverse con la configuración que estaba en vigor. Pero todos los clientes se caen a la vez, y la máquina no reporta nada anormal — porque no pasó nada anormal. Por eso el `commit` **rechaza** un cambio que remapea suscriptores hasta que se pida por su nombre, con `commit remap`.

:::

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Pool: campos de mapeo](/s/wiki-es/doc/pool-campos-de-mapeo-7zhC3pVuPi) | Prefijos, tamaño del bloque, rango de puertos, política, modo, VRF y reserva |
| [Pool: timeouts y límites por suscriptor](/s/wiki-es/doc/pool-timeouts-y-limites-por-suscriptor-f6FdriPpPQ) | Timeouts del pool, cuántos bloques y sesiones puede tener cada suscriptor, alarma de uso |
| [Pool: bypass, reenvío de puertos, filtro, MSS y ALGs](/s/wiki-es/doc/pool-bypass-reenvio-de-puertos-filtro-mss-y-algs-ADOPO1nWsu) | Qué no se traduce, cómo abrir un puerto, el comportamiento NAT, el MSS y los ALGs |
| [Pool NAT64: suscriptores solo IPv6](/s/wiki-es/doc/pool-nat64-suscriptores-solo-ipv6-r5b3kEqjN4) | El pool con lado interno IPv6, y qué cambia en él |
| [Pool: prefix-list, rango de puertos y reserva](/s/wiki-es/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7) | Lados por prefix-list, el rango de puertos de un suscriptor, la reserva y los bloques extra |
| [Pool: quitar un ajuste y el ejemplo completo](/s/wiki-es/doc/pool-quitar-un-ajuste-y-el-ejemplo-completo-Y5U94za08d) | `no` en cada campo y un pool entero |

# Ver también

* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — estos campos aplicados a tareas reales
* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — por qué algunos campos cortan sesiones
* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) — el pool NAT64 puesto en producción: rutas, PREF64, DNS64, registros y el par
