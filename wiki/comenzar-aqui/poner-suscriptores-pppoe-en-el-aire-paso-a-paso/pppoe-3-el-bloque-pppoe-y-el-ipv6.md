# PPPoE 3: el bloque pppoe y el IPv6

Tercer paso de la guía PPPoE: decirle al equipo dónde atender a los suscriptores, qué dirección darle a cada uno y, si usted quiere, activar el IPv6 en las sesiones.

# 4. Escriba el bloque `pppoe`

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp1s0.100
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 192.0.2.53
prisma# [edit pppoe] dns 192.0.2.54
prisma# [edit pppoe] tcp-mss 1452
```

| Línea | Qué decide |
|-------|------------|
| `interface enp1s0.100` | Dónde atiende PPPoE el equipo. Puede haber varias, todas de la misma placa. En cualquier otra interfaz (el uplink, un puerto `inside`) un PADI (el pedido inicial del CPE) se descarta y nadie responde |
| `gateway 100.64.0.1` | La dirección del equipo en cada sesión. Obligatoria |
| `address-pool ...` | Direcciones para quien el RADIUS no envía `Framed-IP-Address`. Prefijo o rango, hasta 16. Puede faltar si el RADIUS siempre envía la dirección |
| `dns ...` | Los resolvedores entregados al CPE, hasta 2 |
| `tcp-mss 1452` | Limita el MSS (el mayor trozo de datos por paquete TCP) en cada sesión: 1492 de MTU de PPPoE menos 40 de encabezados. Evita conexiones que abren y se traban |

Lo que queda fuera toma el valor por defecto:

* `mtu` 1492
* los tres métodos de autenticación (PAP, CHAP, MS-CHAPv2)
* `session-limit` 16.000 sesiones
* `ac-name` `prisma-routing`


:::warning
Si el equipo va a tener más de 16.000 suscriptores, ajuste `session-limit` ahora y lea su línea en la referencia. El techo que acepta el equipo depende de su RAM y solo crece de verdad después de guardar y reiniciar.

:::

# 5. IPv6 en las sesiones (opcional)

Sin ninguna línea `ipv6`, la sesión es solo IPv4. Con ellas, cada sesión recibe:

* un /64 de WAN por RA (el CPE arma la dirección por sí solo, por SLAAC);
* si el CPE lo pide, un prefijo delegado por DHCPv6 para la LAN del cliente.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:db8::53
```

| Línea | Qué entrega |
|-------|-------------|
| `ipv6 prefix-pool` | El /64 de WAN de cada sesión, cuando el RADIUS no envía `Framed-IPv6-Prefix` |
| `ipv6 delegated-pool ... length 56` | Un /56 para la LAN de cada cliente, cuando el RADIUS no envía `Delegated-IPv6-Prefix` |
| `ipv6 dns` | Resolvedores IPv6, en el RA y en DHCPv6 |

Si su RADIUS entrega los prefijos de todos, `ipv6 enable` activa el IPv6 sin ningún pool.


:::info
El IPv6 del suscriptor se **enruta**, no pasa por el CGNAT. Los prefijos de los dos pools tienen que ser alcanzables desde internet, anunciados por este equipo o por otro, como cualquier red suya.

:::

# Próximo paso

[PPPoE 4: plan de ancho de banda, Disconnect y CoA](/s/wiki-es/doc/pppoe-4-plan-de-ancho-de-banda-disconnect-y-coa-CEbDFqcQfR)
