# Rutas estáticas: el bloque router static

Esta página muestra cómo crear rutas estáticas: las rutas que usted escribe a mano, sin ningún protocolo. Es lo primero que se configura en un equipo nuevo.


:::info
**En pocas palabras:** dentro de `router static`, cada ruta es `<prefijo> next-hop <próximo-salto>`. Una ruta es el par prefijo + próximo salto: escribir el mismo par otra vez cambia la ruta. Las rutas de una VRF van en el bloque `vrf <nombre>`.

:::

# Ejemplo completo

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```


1. La ruta por defecto IPv4 sale por `200.150.0.1`.
2. `192.168.0.0/24` sale por `172.16.0.1`, con distancia 200, marca 100 y una descripción.
3. `2001:db8::/32` es IPv6 — la familia sale del propio prefijo.

# Los comandos

| Comando | Qué hace |
|---------|----------|
| `<prefijo> next-hop <próximo-salto\|interface\|blackhole\|Null0\|reject>` | una ruta estática |
| `... distance <1-255>` | la distancia administrativa (la preferencia entre rutas de orígenes diferentes); sin ella vale la del enrutamiento |
| `... tag <1-4294967295>` | una marca numérica, que una política de redistribución puede comparar |
| `... bfd [multi-hop] [source <dirección>] [profile <nombre>]` | la ruta sale de la tabla mientras la sesión BFD hasta el próximo salto esté caída ([BFD](/s/wiki-es/doc/bfd-la-caida-del-vecino-en-milisegundos-MCSeIRLv0b)) |
| `... description <texto>` | un texto suyo sobre la ruta, hasta 63 caracteres; va siempre al final |
| `no <prefijo> next-hop <próximo-salto>` | elimina la ruta, con la distancia, el tag y la descripción que tenga |
| `exit`  | sale del bloque |

* `distance` y `tag` pueden ir en cualquier orden.
* **Una ruta es el prefijo y el próximo salto.** Escribir el mismo par otra vez cambia esa ruta, no crea una segunda al lado. Para cambiar solo la descripción, escriba la ruta entera otra vez con la descripción nueva.
* **La familia sale del prefijo.** Un prefijo con dos puntos es IPv6 y no puede ser otra cosa, así que no existe un comando para cada familia. Pedir la familia otra vez sería darle al operador la oportunidad de contradecirse.
* **La descripción queda guardada en el propio equipo**, porque el enrutamiento no tiene dónde guardarla. Aparece en `show configuration` y `show running-config` junto a la ruta, entra en el `commit` y en el `rollback` como cualquier otro cambio, y desaparece sola si la ruta deja de existir.


:::warning
**La forma** `**route <prefijo> <próximo-salto>**` **dentro del bloque ya no existe.** Se rechaza en el prompt y también en un archivo guardado. Un equipo cuyo archivo guardado todavía tiene esa forma rechaza el archivo entero en el arranque y sube sin ninguna configuración. En un equipo que tiene rutas estáticas, ejecute `save` después de actualizar y antes de reiniciar: graba las rutas en vigor ya en la forma nueva. [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) lo explica.

:::

# Próximo salto fuera de cualquier red: rechazado

`commit check` rechaza un próximo salto que no está en ninguna red conectada:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

Si se aceptara, esa ruta quedaría en el FRR y nunca llegaría a la tabla de reenvío.

El rechazo nombra la ruta **en el bloque en que está** — `router static / 10.55.0.0/16 next-hop ...` — y no como una línea suelta. Es así incluso cuando la ruta se escribió en la raíz, con la grafía del enrutamiento, `ip route ...`: el equipo muestra dónde vive la ruta en la configuración, que es donde usted la va a editar. Una estática dentro de una VRF no tiene ninguna grafía de raíz que buscar, y por eso aparece el bloque.

# Rutas de una VRF

`**router static**` **es la tabla principal.** Las rutas estáticas de una VRF (una tabla de enrutamiento separada) van en el bloque `vrf <nombre>` del enrutamiento, con su grafía — `ip route <prefijo> <próximo-salto>` o `ipv6 route ...` —, y el bloque se cierra con `exit` o `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

* El `commit check` verifica el próximo salto en la tabla **de esa VRF**, no en la principal: un próximo salto que solo existe en la principal se rechaza ahí, y uno que solo existe en la VRF se acepta.
* Una VRF que el enrutamiento todavía no tiene activa — sin el `vrf <nombre> table <n>` que crea su dispositivo en Linux — no tiene tabla contra la cual verificar. El equipo dice que esas rutas no se verificaron, y no las rechaza.

# Cómo saber si salió bien

`show route` debe listar la ruta con el próximo salto y la interfaz, y `forward` en la columna `Kind` (vea [Ver la tabla de rutas y los daemons](/s/wiki-es/doc/ver-la-tabla-de-rutas-y-los-daemons-essCQ4yAHH)).

# Próximo paso

* [OSPF y OSPFv3: los bloques router ospf y router ospf6](/s/wiki-es/doc/ospf-y-ospfv3-los-bloques-router-ospf-y-router-ospf6-OpBGsXBBmi)
