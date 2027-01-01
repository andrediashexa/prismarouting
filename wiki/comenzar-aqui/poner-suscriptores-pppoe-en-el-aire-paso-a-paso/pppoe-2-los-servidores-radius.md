# PPPoE 2: los servidores RADIUS

Segundo paso de la guía PPPoE: registrar los servidores RADIUS que autentican a los suscriptores y reciben la contabilidad (el registro de inicio, uso y fin de cada sesión).

# 3. Registre los servidores RADIUS

El RADIUS va en un bloque propio, `aaa` > `radius`, y no dentro de `pppoe`:

```
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] mode failover
prisma# [edit aaa / radius] nas-identifier bng-centro
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
```

* Cada servidor autentica y recibe contabilidad (puertos 1812 y 1813), si usted no indica otra cosa.
* Para separar los papeles, use `role auth` o `role acct` al final de la línea del servidor.
* Para otros puertos, use `auth-port` y `acct-port`.
* Hasta ocho servidores.

# Failover o round-robin

| `mode` | Qué pasa | Cuándo elegirlo |
|------|----------|-----------------|
| `failover` (el valor por defecto) | Todo pedido va al servidor de menor `priority`. Si no responde, el pedido pasa al siguiente, y el que quedó mudo queda fuera durante `dead-time` segundos | Un servidor principal y uno de reserva |
| `round-robin` | Cada pedido va al siguiente servidor activo, en rotación | Servidores equivalentes, para repartir la carga |

En los dos modos, la contabilidad de una sesión nunca se divide. El Interim y el Stop van al servidor que recibió su Start, mientras responda. Y una sesión nunca se cae porque la contabilidad quedó sin respuesta.

Los tiempos por defecto (`timeout` 3 s, `retries` 1, `dead-time` 30 s) ya hacen que un servidor caído le cueste segundos a **un** suscriptor y nada a los demás. Cámbielos solo si tiene un motivo.


:::info
El secreto nunca aparece en una pantalla. `show running-config` y `show configuration compare` muestran `<set, not shown>` en su lugar.

:::

# Próximo paso

[PPPoE 3: el bloque pppoe y el IPv6](/s/wiki-es/doc/pppoe-3-el-bloque-pppoe-y-el-ipv6-wiIoqq0UwK)
