# SSH: puerto, direcciones y login del root

Esta página lista los ajustes del SSH del equipo: puerto, direcciones de escucha, login del root y contraseña. Todo cambio aquí se vuelve `commit confirmed 10` solo, porque puede cortar su sesión.


:::info
**En pocas palabras:** por defecto el SSH escucha en todas las direcciones, IPv4 e IPv6, en el puerto 22, con root solo por clave. El `commit` rechaza una configuración en la que nadie puede entrar, o en la que nadie que entra puede cambiar nada.

:::

# Los comandos

```
configure
 ssh port <1-65535>
 ssh listen-address <dirección> [<dirección> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| Ajuste | Por defecto | Qué hace |
|--------|-------------|----------|
| `ssh port` | `22`        | el puerto del SSH |
| `ssh listen-address` | `0.0.0.0 [::]` (todas las direcciones, IPv4 e IPv6) | en qué direcciones responde el SSH |
| `ssh permit-root-login` | `prohibit-password` | cómo puede entrar el root |
| `ssh password-authentication` | `yes`       | si se acepta contraseña |

| Valor de `permit-root-login` | Significado |
|----------------------------|-------------|
| `yes`                      | contraseña o clave |
| `no`                       | de ninguna forma |
| `prohibit-password`        | solo clave  |
| `forced-commands-only`     | solo comandos forzados |

# Direcciones de escucha

**Desde la versión 0.152.5,** `**ssh listen-address**` **acepta una lista**, IPv4 e IPv6 juntas, como `snmp listen-address` y `api listen-address` desde la 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

El SSH pasa a responder en cada dirección de la lista, y solo en ellas. `show running-config` muestra la IPv6 entre corchetes, como la escribe el propio sshd: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* `listen-address` tiene que ser una dirección. Cualquier otra cosa se rechaza en el prompt, porque el SSH rechazaría su propio archivo y no arrancaría — en un equipo cuyo otro camino es un cable serial.
* **Sin** `**listen-address**` — o después de `no ssh listen-address` — el SSH responde en todas las direcciones del equipo, **IPv4 e IPv6** (`0.0.0.0 [::]`), que es el valor por defecto del propio sshd. Hasta la 0.152.4, cualquier `commit` que tocara el `ssh` grababa `ListenAddress 0.0.0.0` y el SSH por IPv6 dejaba de responder.
* **Una dirección que el equipo no tiene se rechaza en el** `**commit**`, antes de avisarle al sshd: `error: ssh listen-address 192.0.2.99: not an address of this box`.
* Una dirección de una interfaz que está en una VRF solo se acepta cuando la gestión está en esa VRF (`system` > `management` > `vrf`), que es lo que le permite al sshd escuchar en ella.
* Un `0.0.0.0` (o `::`) junto con una dirección de la misma familia se rechaza: el comodín ya escucha en todas.
* **Una configuración guardada antes de la 0.152.5 carga igual.** Una sola dirección sigue siendo una sola dirección. Un equipo que nunca tuvo un `commit` de `ssh` guardó `ssh listen-address [::]` — la primera dirección del valor por defecto del sshd, leída sola. Cargada en un equipo en el que el sshd está en el valor por defecto, esa línea sigue valiendo IPv4 e IPv6, en lugar de quitar el SSH por IPv4 en el arranque.

# Las protecciones para no quedarse afuera

**El** `**commit**` **rechaza una configuración en la que nadie más puede entrar por SSH**, o en la que nadie que entra puede cambiar nada — quitarle el rol al último administrador, por ejemplo. La consola no cuenta: puede no estar al alcance de quien está configurando. Los mensajes están en [Rechazos de acceso: SSH y cuentas](/s/wiki-es/doc/rechazos-de-acceso-ssh-y-cuentas-z3klTPNAfe).

Además, cualquier cambio en `ssh` se aplica como `commit confirmed 10` ([commit confirmed](/s/wiki-es/doc/commit-confirmed-la-red-de-seguridad-para-cambios-en-remoto-d2uu2FnN0Q)).

# Cómo saber si salió bien

Abra una **segunda** sesión SSH por la dirección nueva antes de confirmar con `commit`. `show running-config` muestra las direcciones configuradas.

# Próximo paso

* [Nombre del equipo y DNS](/s/wiki-es/doc/nombre-del-equipo-y-dns-BahQeQiEIx)
