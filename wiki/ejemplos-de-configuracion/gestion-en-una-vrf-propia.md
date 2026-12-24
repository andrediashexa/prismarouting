# Gestión en una VRF propia

La interfaz de gestión y sus rutas en una VRF, para que la ruta default de los suscriptores quede sola en la tabla principal y el equipo siga respondiendo SSH, API y SNMP por el gateway de gestión.

## Qué va a montar

```mermaid
flowchart LR
    NOC["NOC<br/>198.51.100.0/24"] --> GW["gateway de gestión<br/>192.0.2.1"]
    GW --> M["enp1s0 · gestión<br/>VRF mgmt, tabla 100<br/>192.0.2.10/24"]
    M --> BOX["Prisma Routing"]
    BOX --> UP["enp3s0 · uplink<br/>tabla principal<br/>203.0.113.2/24"]
    UP --> ISP["upstream<br/>203.0.113.254"]
```

Sin la VRF, la ruta default del instalador (el camino por el que usted llega al equipo) y la default de los suscriptores compiten por la misma tabla, y gana la del instalador: el tráfico de los suscriptores sale por la gestión, o se descarta. Con la VRF, cada una tiene su tabla.

## La configuración completa

```
vrf mgmt table 100
interface enp1s0
 description gerencia
 vrf 100
 exit
interface enp3s0
 description uplink
 ipv4 address 203.0.113.2/24
 cgnat outside
 no shutdown
 exit
! routing
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254 description upstream
 exit
system
 management
  vrf mgmt
  exit
 exit
```

El ejemplo es el de un equipo con una sola interfaz de gestión, que es la del instalador. La dirección de gestión (`192.0.2.10/24`) **no** va en el bloque: queda donde el instalador la puso, y la interfaz solo entra en la VRF con ella. Para que el SSH responda solo en la gestión, agregue `ssh listen-address 192.0.2.10`.

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`      | su interfaz de gestión | en `show hardware`, debajo de `Reserved for Linux:`, si es solo de Linux |
| `vrf mgmt table 100`, `vrf 100` | el nombre de la VRF y el número de la tabla | el número es el mismo en las dos líneas |
| `192.0.2.1`, `198.51.100.0/24` | el gateway de gestión y la red desde la que usted administra el equipo | la ruta tiene que apuntar a un gateway que la interfaz de gestión alcance |
| `203.0.113.254` | el upstream de los suscriptores | la default de los suscriptores va en `router static`, la tabla principal |


:::warning
**Usted está cambiando el camino por el que llega al equipo.** Aplique con `commit confirmed 10`, abra una sesión **nueva** por la dirección de gestión y solo entonces confirme con `commit`. Si nada más alcanza el equipo, en 10 minutos deshace todo solo.

:::


:::info
**El IPFIX por UDP generado por el dataplane sale siempre por la tabla principal**, y no sigue la gestión. Un colector alcanzable solo por la red de gestión necesita una ruta en la tabla principal.

:::

## Cómo aplicar


1. `configure` y pegue el bloque completo.
2. `commit check` dice qué falta antes de aplicar (por ejemplo, `management vrf mgmt: no such VRF here`).
3. `commit confirmed 10`, una sesión nueva por la gestión, y `commit` para confirmar.
4. `save`, solo después de confirmar: un `save` dentro de la ventana graba un cambio aún no confirmado.

# Cómo comprobar

```
prisma> show running-config
```

* La interfaz de gestión aparece con `vrf 100`, y el bloque `system` > `management` con `vrf mgmt`.
* Una conexión **nueva** de SSH por la dirección de gestión abre, y la default de los suscriptores (`0.0.0.0/0` hacia el upstream) está en la tabla principal, sola.


:::success
El equipo responde por SSH por la VRF de gestión, y el tráfico de los suscriptores sale por el upstream, sin competir por la tabla con la gestión.

:::

# Véase también

* [Gerência numa VRF própria](/s/wiki/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) — el paso a paso, qué entra y qué sale, y qué sobrevive a un reboot
* [Configuração de interface](/s/wiki/doc/configuracion-de-interfaz-5s5Ar68nsg) — el bloque `vrf` de una interfaz
