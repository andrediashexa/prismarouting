# OSPF y OSPFv3: los bloques router ospf y router ospf6

Esta página lista los comandos de los bloques `router ospf` (OSPF para IPv4) y `router ospf6` (OSPFv3, para IPv6). **OSPF** es el protocolo con el que los routers de su red intercambian rutas entre sí.


:::info
**En pocas palabras:** `router ospf` y `router ospf6` son **instancias separadas**, y no activan la interfaz de la misma forma. En OSPFv2 la interfaz entra con `network <prefijo> area <área>` en el bloque. En OSPFv3 entra con `ipv6 ospf6 area <área>` **en el bloque de la interfaz**.

:::

# Dos instancias, no dos mitades

`router ospf` lleva IPv4; `router ospf6` lleva IPv6. Un equipo puede correr las dos al mismo tiempo.

# Ejemplo: OSPFv3 en una interfaz

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```


1. `router ospf6` crea la instancia OSPFv3; `ospf6 router-id` le da un identificador.
2. En el bloque `interface enp1s0`, `ipv6 ospf6 area 0` pone el puerto en el área 0.
3. `commit` aplica.


:::warning
Si usted escribe solo el `router ospf6` y espera que encuentre las interfaces solo, la configuración se acepta y no sube ninguna adyacencia: falta la línea en la interfaz.

:::

# Qué ofrece el bloque `router ospf`

## Identidad e interfaces

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ospf router-id` | `<A.B.C.D>` | el identificador de este equipo en el OSPF |
| `network` | `<A.B.C.D/M> area <área>` | corre OSPF en las interfaces que cubre ese prefijo |
| `area`  | `<área> ...` | ajustes de un área, en la sintaxis del FRR |
| `passive-interface` | `<interfaz>` | corre OSPF en la interfaz sin enviar hello — lo que debe ser todo puerto orientado a suscriptores. El FRR lo guarda como `ip ospf passive` en el bloque de la interfaz |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | un vecino en una red no broadcast |

## Qué anunciar

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nombre>\|policy <política>]` | anuncia `0.0.0.0/0`; con `policy`, mientras haya una ruta que la política acepte ([Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN)) |
| `export` | `<política>` | exporta al OSPF lo que acepte una política de `policy-options`; lo que ningún término acepta **no** se exporta |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <nombre>]` | inyecta rutas de otro origen. `bgp` en un equipo de borde es una tabla entera dentro del IGP: asígnele una route-map |

## Costos y tiempos

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `auto-cost reference-bandwidth` | `<1-4294967>` | en Mbit/s. Sin esto, todo enlace de 100 Mbit/s para arriba cuesta 1, y en un equipo de 10G no hay elección de camino |
| `maximum-paths` | `<1-256>` | cuántos caminos de igual costo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada cambio de adyacencia |
| `timers throttle spf` | `<retardo> <espera-inicial> <espera-máxima>` | en milisegundos |
| `distance` | `<1-255>` | distancia administrativa |

# Qué ofrece el bloque `router ospf6`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ospf6 router-id` | `<A.B.C.D>` | el identificador de este equipo en el OSPFv3; tiene forma de dirección IPv4 y no es una dirección |
| `area`  | `<área> ...` | ajustes de un área |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <nombre>]` | inyecta rutas de otro origen |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nombre>]` | anuncia `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | como en el OSPF |
| `maximum-paths` | `<1-256>` | cuántos caminos de igual costo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada cambio de adyacencia |
| `timers throttle spf` | `<retardo> <espera-inicial> <espera-máxima>` | en milisegundos |
| `distance` | `<1-255>` | distancia administrativa |

No hay `network` ni `export` en el OSPFv3: la interfaz entra por la línea `ipv6 ospf6 area` en su bloque.

# Exportar por política

`export <política>` rechaza una política que dependa de lo que solo lleva una ruta BGP — comunidad, AS-path, local-preference, prepend, próximo salto —, en lugar de ignorarlo en silencio. Las políticas se escriben en `policy-options`, descrito en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN). `test policy <política> <prefijo>` dice qué hace con una ruta antes de aplicarse.

Las declaraciones de OSPF que van **en la interfaz** (`ip ospf ...`, `ipv6 ospf6 ...`) están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg). Una MTU diferente en los dos lados traba la adyacencia: vea [Tres trampas de enrutamiento](/s/wiki-es/doc/tres-trampas-de-enrutamiento-aB89pbq8bk).

# Próximo paso

* [IS-IS y el drenaje para mantenimiento](/s/wiki-es/doc/is-is-y-el-drenaje-para-mantenimiento-MtxExerUWF)
