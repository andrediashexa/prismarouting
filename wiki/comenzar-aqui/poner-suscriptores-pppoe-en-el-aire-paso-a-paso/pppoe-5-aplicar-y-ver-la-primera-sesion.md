# PPPoE 5: aplicar y ver la primera sesión

Quinto paso de la guía PPPoE: aplicar la configuración, grabarla en disco y verificar que el primer suscriptor se conectó.

# 8. Aplique y grabe

Revise lo que va a entrar, aplique y grabe:

```
prisma# [edit] show configuration compare
prisma# [edit] commit comment "BNG: PPPoE na VLAN 100"
prisma# [edit] exit
prisma> save
```

En el `compare`, todo lo que tiene `+` es lo que entra, con los secretos en blanco.

El `commit` revisa el bloque antes de aplicar. Rechaza, diciendo por qué, lo que no funcionaría:

* sin `interface` o sin `gateway`;
* nadie para autenticar, nadie para dar dirección;
* interfaces de acceso en dos placas;
* una subinterfaz sin `vlan`;
* una interfaz que el dataplane no tiene;
* un `address-pool` fuera de todo pool del CGNAT;
* un `dynamic-authorization listen` en una dirección que el equipo no tiene.

El `commit check` dice exactamente lo mismo antes de aplicar nada. Puede ejecutarlo primero, antes de la ventana de mantenimiento. Una vez aceptado, el `commit` imprime una línea `pppoe:` que dice qué hizo el plano de control PPPoE. Un cambio que solo releyó el RADIUS termina en `no session dropped`.


:::warning
`commit` hace que valga ahora; `save` lo graba en disco. Sin el `save`, todo desaparece en el próximo arranque.

:::

# 9. Verifique la primera sesión

Conecte un CPE en la VLAN 100 con un usuario que su RADIUS conozca y verifique, en este orden.

## El plano de control y la configuración

```
prisma> show pppoe summary
```

| Línea | Lo que debe decir |
|-------|-------------------|
| `control plane` | `running`. `configured, NOT running` es un plano de control que no arrancó: vea `show log kind exit` |
| `sessions` | Cuántas sesiones están activas, iniciando y terminando |
| `session trail` | Cuántas líneas ya grabó el historial de sesiones. `NOT written` es una sesión por la que el equipo no puede responder |
| `access interfaces` | `enp1s0.100`      |
| `radius` y una línea por servidor | El modo, los tiempos y cada servidor con su papel. `failed` al lado de un servidor que no está respondiendo |
| `rate limit` | De dónde viene el plan y el valor por defecto, y debajo lo que aplica cada sentido (shaper o policer) |

## Las sesiones

```
prisma> show pppoe sessions
```

Una línea por sesión: el id (el mismo `Acct-Session-Id` que recibió el RADIUS), el usuario, la dirección que recibió, el plan en descarga/subida (`-` sin límite) y hace cuánto tiempo está activa. Una sesión que todavía se está autenticando muestra `start` en lugar del tiempo. Con IPv6, debajo vienen las líneas `ipv6` (la WAN) y `delegated` (el prefijo de la LAN).

## Una sesión completa

Use el id de la primera columna:

```
prisma> show pppoe session <id>
```

Muestra la MAC del CPE, los prefijos IPv6, el tráfico y, para cada sentido limitado, cuánto pasó, cuánto esperó en la cola y cuánto se descartó. Es la pantalla para cuando el suscriptor dice que el plan no llega.

## Su tráfico en el CGNAT

Use la dirección que recibió la sesión:

```
prisma> show cgnat subscriber 100.64.0.10
```

Después de que el suscriptor navega, aparecen su bloque de puertos y sus sesiones, como para cualquier suscriptor del pool.

## En su RADIUS

Cada sesión deja un Accounting-Start, las actualizaciones intermedias cada 300 s (`interim-interval`) con sus bytes y, al caerse, un Accounting-Stop.

## Tirar una sesión de prueba

Use `clear pppoe session <id>` (o `user <nome>`, `address <A.B.C.D>`, `all`). El CPE recibe PADT (el aviso de fin de sesión), el RADIUS recibe el Stop, y el CPE marca de nuevo.

# Próximo paso

[PPPoE 6: quién tenía la dirección](/s/wiki-es/doc/pppoe-6-quien-tenia-la-direccion-E30ns21P8M)
