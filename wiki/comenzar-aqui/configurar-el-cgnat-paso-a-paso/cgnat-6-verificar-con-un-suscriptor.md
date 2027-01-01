# CGNAT 6: verificar con un suscriptor

Último paso de la guía de CGNAT: verificar el pool, ver un suscriptor real antes y después de navegar, y responder quién estaba detrás de una dirección pública y de un puerto.

# 10. El pool

```
prisma> show cgnat pool
```

```
pool residencial [deterministic / interleaved]
  inside       100.64.0.0+1024 (1024 addresses, 1 range(s))
  outside      203.0.113.0+16 (16 addresses, 1 range(s))
  ports        1024-65535 (64512 per IP)
  block        512 ports -> 126 blocks per public IP
  sharing      126:1
  per sub      512 ports (one block)
  capacity     2016 subscribers (usable 1024)
```

`capacity` es cuántos suscriptores admiten las direcciones públicas. `usable` es cuántos tiene el `prefix-inside`. Si `usable` es mayor que `capacity`, faltan direcciones públicas.

# Un suscriptor, antes de navegar

En el determinístico el equipo ya conoce su dirección y sus puertos:

```
prisma> show cgnat subscriber 100.64.0.5
```

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  no live state: this subscriber holds no block and has no sessions on this box
```

# El mismo suscriptor, después de abrir una página

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  block 0  203.0.113.5  ports 1024-1535   3 of 512 in use (0%), 509 free
           tcp 3, udp 1, other 0, of 512 ports each
  sessions 4   refusals: ports 0, session cap 0, rate cap 0
```

* `3 of 512 in use` son los puertos en uso en ese momento por el protocolo que más usa.
* La línea de abajo separa: el bloque tiene 512 puertos de TCP **y** 512 de UDP, y el mismo puerto público sirve a los dos al mismo tiempo (hasta la 0.162.12, los dos compartían los 512).
* `refusals` en cero quiere decir que no se le rechazó nada por falta de puertos.


:::info
El tráfico del suscriptor hacia el **propio equipo** (el `ping` al gateway `100.64.0.1`, un `ssh` o una consulta DNS a él) no se traduce ni abre sesión. Llega al equipo con la dirección del suscriptor, y `show cgnat drops` lo cuenta en `everything else it counted`, en la línea `packets to this box itself, left untranslated`. No es una pérdida.

:::

# Quién está cerca de llenar el bloque, y qué no pasó

```
prisma> show cgnat top
```

```
subscriber       pool               ports  full  blocks  refusals   tcp   udp
100.64.0.5       residencial      3/512      0%       1         0     3     1
1 subscriber(s) holding blocks
```

```
prisma> show cgnat drops
```

```
bpa-in2out
  nothing dropped
  everything else it counted
            14  packets translated
             3  sessions created
```

# ¿Quién estaba detrás de esta dirección y de este puerto?

Es la pregunta de un oficio judicial o de una denuncia de abuso:

```
prisma> show cgnat translation 203.0.113.5 1029
```

```
203.0.113.5:1029  ->  100.64.0.5
  pool residencial, block 5, DETERMINISTIC
  from the FORMULA. It holds for any instant, past or present, as long as this pool's addresses and block size have not changed since. No allocation record is involved.
```

En el determinístico esa respuesta vale para cualquier momento, pasado o presente, mientras las direcciones y el `block-size` del pool no cambien. Por eso cambiar el mapeo de un pool en uso no es trivial.


:::warning
**Cambiar** `**prefix-inside**`**,** `**prefix-outside**`**,** `**block-size**`**,** `**ports**`**,** `**policy**` **o** `**mode**` **en un pool en uso cambia la dirección y los puertos de casi todos, y tira todas las sesiones del pool.** El equipo no deja que esto pase por error: el `commit` lo rechaza, dice cuántos suscriptores cambian y le pide que confirme por el nombre.

```
error: this change re-maps subscribers that already have mappings
    1008 of 1024 subscribers change public address or port block; 0 hold live
    state right now
```

Para crecer sin tirar a nadie, el camino es un **segundo pool**. Vea [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX).

:::

# Cómo saber si salió bien

Revise la lista completa en [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt).
