# IS-IS y el drenaje para mantenimiento

Esta página lista los comandos del bloque `router isis <nombre>` y muestra cómo drenar el equipo antes de un mantenimiento. **IS-IS** es un protocolo de enrutamiento interno, como el OSPF, común en el núcleo de los proveedores.


:::info
**En pocas palabras:** sin `net` la instancia no sube. Para sacar el equipo del camino de tránsito antes de trabajar en él, active `set-overload-bit`. El riesgo no es activarlo: es **olvidarlo activado**. Verifíquelo con `show isis adjacency`.

:::

# Ejemplo: drenar el equipo

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

Con el bit activado, el equipo les dice a todos que **no transiten por él**. Lo que termina en él sigue siendo alcanzable, pero deja de ser camino de tránsito — que es lo que usted quiere antes de trabajar en un equipo en producción. `no set-overload-bit` lo quita.

# Qué ofrece el bloque `router isis <nombre>`

## Identidad y niveles

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | la dirección NSAP de este equipo; sin ella la instancia no sube |
| `is-type` | `level-1\|level-2-only\|level-1-2` | en qué niveles participa el equipo; el núcleo de un proveedor suele correr `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` se detiene en 63 y no expresa una topología de 10G para arriba; `transition` envía los dos durante una migración |
| `topology ipv6-unicast` |           | un SPF separado para IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | les dice a todos que no transiten por este equipo |

## Qué anunciar

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `export` | `<política>` | exporta al IS-IS lo que acepte una política; lo que ningún término acepta no se exporta |
| `redistribute ipv4\|ipv6` | `<origen> level-1\|level-2 [metric <n>] [route-map <nombre>]` | inyecta rutas de otro origen |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <nombre>\|policy <política>]` | anuncia una ruta por defecto |

## Autenticación

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `domain-password` | `[clear\|md5] <contraseña>` | autenticación de nivel 2; nunca se vuelve a mostrar |
| `area-password` | `[clear\|md5] <contraseña>` | autenticación de nivel 1; nunca se vuelve a mostrar |

## Tiempos y tamaños

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `log-adjacency-changes` |           | registra cada cambio de adyacencia |
| `lsp-mtu` | `<128-4352>` | el LSP más grande que genera el equipo; si es mayor que la menor MTU de las interfaces, no salen |
| `lsp-gen-interval` | `<1-120>` | segundos entre regeneraciones de LSP |
| `spf-interval` | `<1-120>` | segundos entre ejecuciones del SPF |
| `max-lsp-lifetime` | `<350-65535>` | segundos que vale un LSP |

Un **LSP** es el anuncio que cada router IS-IS envía con lo que conoce. `export <política>` rechaza una política que dependa de lo que solo lleva una ruta BGP, como en el OSPF. Las declaraciones de IS-IS que van **en la interfaz** (`ip router isis`, `isis ...`) están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

# El drenaje: el bit de sobrecarga

`set-overload-bit on-startup <0-86400>` lleva el bit durante esa cantidad de segundos después de que sube el protocolo. Así el equipo que acaba de reiniciar no atrae tráfico de tránsito antes de haber convergido.

El modo de falla de esta función no es activarla: es **olvidarla activada**. Un equipo drenado funciona, atiende, responde a todo lo que usted pregunte, y no lleva el tráfico que debería — durante semanas, si nadie lo mira.

# Cómo saber si salió bien

```
show isis adjacency
```

Con el bit activado, la pantalla dice `overload bit set`.


:::info
Esa línea se lee del **LSP que este equipo está inundando**, no de la configuración que pidió el bit. La diferencia es justamente el punto: un drenaje informado por las palabras que lo pidieron se informa con una línea que puede no haber surtido efecto. Lo que afirma la pantalla es lo que están recibiendo los vecinos.

Del lado del vecino, el mismo hecho aparece en el `show isis database`, en la última columna `ATT/P/OL` de la línea del LSP de este equipo: `OL` es el tercero de los tres, y vale `0/0/1` cuando el bit está activado.

:::

# Próximo paso

* [BFD: la caída del vecino en milisegundos](/s/wiki-es/doc/bfd-la-caida-del-vecino-en-milisegundos-MCSeIRLv0b)
