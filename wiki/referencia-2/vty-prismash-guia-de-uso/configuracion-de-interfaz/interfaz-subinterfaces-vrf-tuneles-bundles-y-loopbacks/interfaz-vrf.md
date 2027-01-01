# Interfaz: VRF

Esta página muestra cómo poner una interfaz en una VRF y cómo crear la VRF de Linux que usa el enrutamiento. Úsela cuando un cliente o la gestión necesita una tabla de enrutamiento propia.


:::info
**En pocas palabras:** una **VRF** es una tabla de enrutamiento separada, como un router dentro del router. `vrf <n>` en la interfaz elige la tabla. `vrf <nombre> table <n>` crea la VRF de Linux con ese nombre, para que el BGP y las estáticas de esa VRF funcionen.

:::

# Poner una interfaz en una VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

* La tabla es numérica, igual que la de un pool: un número, un significado.
* La tabla 0 es la de por defecto y no hace falta escribirla.
* Mover una interfaz de VRF **lleva las direcciones con ella**: se eliminan, la interfaz cambia de tabla, y las direcciones vuelven. Usted escribe solo la línea del `vrf`; lo demás es consecuencia.

# La VRF de Linux: `vrf <nombre> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

**Por qué existe.** El enrutamiento llama a una VRF por su **nombre** (`router bgp 65000 vrf red`, el bloque `vrf red` con sus estáticas) y encuentra su tabla mediante un dispositivo VRF de Linux con ese nombre.

**Qué hace.** `vrf red table 10` crea ese dispositivo en la tabla 10, la misma del `vrf 10` de las interfaces. Después pone en él el lado Linux de cada una de esas interfaces (el par de linux_cp, o el `linux-name`). Después del commit, el BGP de la VRF levanta sin ningún paso en Linux.

| Usted hace | En Linux |
|------------|----------|
| `vrf red table 10` | Crea `red` en la tabla 10 y la activa |
| `vrf 10` en una interfaz | Su lado Linux entra en `red` |
| `no vrf` en una interfaz | Su lado Linux sale de `red` |
| `no vrf red table` | Elimina `red`; las interfaces salen con ella |

Sin `table`, `vrf red` sigue siendo el bloque del enrutamiento, como antes.

## Lo que se rechaza

* nombres que empiezan con `prisma-` (la `prisma-bp` es del propio equipo);
* el nombre `default`;
* las tablas 253 a 255, del propio Linux;
* una tabla que ya es de otra VRF;
* la tabla de la `prisma-bp` (128).

La `prisma-bp` no aparece en `show running-config` y nunca se toca.

## Dónde queda guardada la VRF

Las VRF aparecen en `show running-config` leídas de Linux. El archivo guardado las vuelve a crear en el arranque, antes de que el enrutamiento las necesite.

# Cómo saber si salió bien

* `show interface <nombre>` muestra la tabla en la línea `vrf`.
* `show running-config` muestra la línea `vrf <nombre> table <n>`, leída de Linux.

# Próximo paso

* [Interfaz: la gestión en una VRF propia](/s/wiki-es/doc/interfaz-la-gestion-en-una-vrf-propia-a07KNHwxgw) — el caso más común de VRF en el equipo
* [Multi-tenant con VRF](/s/wiki-es/doc/multi-tenant-con-vrf-VtS5k4vFue) — cuando cada cliente tiene su propia tabla
