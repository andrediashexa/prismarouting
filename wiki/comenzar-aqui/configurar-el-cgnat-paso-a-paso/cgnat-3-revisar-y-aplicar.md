# CGNAT 3: revisar y aplicar

Tercer paso de la guía de CGNAT: ver qué va a cambiar, pedirle al equipo que valide sin aplicar, y aplicar.

# 5. Revise lo que va a cambiar, antes de cambiarlo

```
prisma# [edit] show configuration compare
```

```
+nat
+ cgnat
+  pool residencial
+   prefix-inside 100.64.0.0/22
+   prefix-outside 203.0.113.0/28
+   block-size 512
+   ports 1024 65535
+   policy interleaved
+   mode deterministic
+   tcp-mss auto
+   exit
+  exit
+ exit
 interface enp1s0
  ipv4 address 100.64.0.1/22
+ cgnat inside
  exit
```

Y, más abajo, la misma línea `+ cgnat outside` en el bloque de `enp2s0`. Todo lo que tiene `+` es lo que entra.

Después pídale al equipo que valide, sin aplicar nada:

```
prisma# [edit] commit check
```

```
configuration check succeeds for CGNAT and the box's own configuration
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

La segunda línea aparece porque la ruta por defecto del paso 2 es configuración de enrutamiento. La VTY verifica su forma, y quien la valida de verdad es el enrutamiento (FRR), en el `commit`.

## El rechazo más común en un pool nuevo

El `commit check` rechaza aquí lo que no funcionaría, y dice por qué. El rechazo más frecuente es el de una dirección pública que también está en una interfaz del equipo:

```
error: pool 'errado': public address 198.51.100.2 is configured on enp2s0
    interface enp2s0 / ipv4 address 198.51.100.2/30
    nat / cgnat / pool errado / prefix-outside 198.51.100.0/30
    cgnat would translate the box's own control-plane traffic on that address:
    bpa-out2in runs before the box decides a packet is for itself, so the BGP
    session or OSPF adjacency on it drops for no apparent reason
    take the address off the interface, or narrow the pool's public range so
    that it does not contain it
```

Existe porque el CGNAT mira el paquete antes de que el equipo decida si es para él mismo. Una dirección de enlace dentro del pool hace que la sesión BGP de ese enlace caiga sin motivo aparente. Corrija el `prefix-outside` a un prefijo que no esté en ninguna interfaz.

# 6. Aplique

```
prisma# [edit] commit comment "pool residencial inicial"
```

```
commit complete
```

El comentario queda en el historial de configuración, junto con la definición del pool. Es lo que usted va a leer dentro de un año, cuando alguien pregunte desde cuándo el mapeo es ese.


:::info
**¿Trabaja a distancia?** `commit confirmed 5` aplica ahora y se deshace solo en cinco minutos si usted no escribe `commit` de nuevo. Si el cambio le corta el acceso, el equipo vuelve a como estaba.

:::

# Próximo paso

[CGNAT 4: anunciar el pool y guardar](/s/wiki-es/doc/cgnat-4-anunciar-el-pool-y-guardar-E8KOTT49Br)
