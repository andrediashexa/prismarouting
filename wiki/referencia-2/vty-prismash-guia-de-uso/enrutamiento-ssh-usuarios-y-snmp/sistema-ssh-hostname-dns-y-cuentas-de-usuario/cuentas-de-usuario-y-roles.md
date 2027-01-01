# Cuentas de usuario y roles

Esta página muestra cómo crear cuentas en el equipo y decidir qué puede cambiar cada una. Todo cambio en `user` se vuelve `commit confirmed 10` solo, porque puede cortar su sesión.


:::info
**En pocas palabras:** `role administrator` cambia todo; `role cgnat-operator` cambia solo el CGNAT; sin `role`, la cuenta solo lee. `operator` va aparte: da el derecho de actualizar, reiniciar y apagar el equipo. La contraseña es siempre un **hash**, nunca texto plano.

:::

# Ejemplo: la sintaxis completa

```
configure
 user <nombre>
  role administrator|cgnat-operator
  operator
  ssh-key <tipo> <clave> [comentario]
  password <hash>
  no role
  no operator
  no ssh-key <clave>
  no password
  exit
 no user <nombre>
```

Genere el hash de la contraseña con:

```sh
openssl passwd -6
```

# Los comandos

| Comando | Qué hace |
|---------|----------|
| `role administrator\|cgnat-operator` | qué puede cambiar la cuenta; sin rol, solo lectura |
| `no role` | devuelve la cuenta a solo lectura |
| `operator` | la cuenta puede actualizar, reiniciar y apagar el equipo y reiniciar el plano de datos |
| `no operator` | quita ese derecho |
| `ssh-key <tipo> <clave> [comentario]` | una clave pública autorizada, tal como aparece en el `authorized_keys`; se puede repetir |
| `no ssh-key <clave>` | quita una clave; basta con su comienzo |
| `password <hash>` | un hash crypt; el texto plano se rechaza |
| `no password` | quita la contraseña |
| `no user <nombre>` | elimina la cuenta; `root` no se puede eliminar — restrínjalo con `ssh permit-root-login` |

`**password**` **recibe un hash crypt, nunca una contraseña en texto plano.** El hash aparece como `password <set, not shown>` en `show this` y `show configuration`.

# `role` — qué puede cambiar la cuenta

| Valor | Qué puede cambiar la cuenta |
|-------|-----------------------------|
| `role administrator` | enrutamiento, CGNAT, cuentas y la propia máquina |
| `role cgnat-operator` | solo la configuración de CGNAT |
| sin `role` | solo lectura                |

**La configuración es la que decide.** El rol se escribe en el bloque del usuario, sale en `show running-config` y sobrevive al `save`. El `commit` lo materializa en los grupos del sistema, agregando los que el rol exige y **quitando** los que ya no exige. Una promoción hecha por fuera, directo en el grupo, se deshace en el commit siguiente: es aquí donde se escribe.

Además del grupo del rol, toda cuenta creada aquí entra en los grupos que dan **alcance** — los sockets del dataplane y los del enrutamiento. Sin ellos la cuenta tiene el cargo y no puede ejercerlo: todo comando falla por permisos, incluso los de lectura. Por eso volver a aplicar el rol por la VTY arregla una cuenta cuyas membresías se desordenaron.

# `operator` — reiniciar y actualizar

**Actualizar, reiniciar, apagar el equipo y reiniciar el plano de datos no vienen de ningún rol.** Desde la 0.149.26 es el `operator`, junto al rol. Da exactamente `system upgrade <versión>`, `system reboot`, `system shutdown` y `system dataplane restart`, en la VTY y por la API, y nada más de lo que es del root.

* Vale con cualquier rol, incluso sin rol: una cuenta del NOC que solo lee la configuración puede ser la que reinicia el equipo.
* Un administrador sin `operator` se rechaza en esos cuatro comandos, por su nombre.
* El `root` ya puede hacer todo eso y no recibe `operator`.

# Los rechazos

Un rol que no existe se rechaza con la lista de los que existen:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

`root` no recibe rol — sus derechos vienen de ser root, no de un grupo:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

* El veredicto va en la primera línea y el motivo en la segunda, dentro del ancho de la consola. Como frase única pasaba de cien columnas, y la terminal la cortaba donde cayera.
* El rechazo vale para cualquier rol dado al `root`, incluso el nombre correcto de un rol que existe: no es el rol lo que está mal, es la cuenta.

Si el cambio deja a nadie capaz de entrar o de configurar, el `commit` lo rechaza: vea [Rechazos de acceso: SSH y cuentas](/s/wiki-es/doc/rechazos-de-acceso-ssh-y-cuentas-z3klTPNAfe).

# Cómo saber si salió bien

`show running-config` muestra el bloque `user` con el `role` y el `operator`. Entre con la cuenta nueva en una **segunda** sesión antes de confirmar con `commit`.

# Ver también

* [Sistema, SSH, hostname, DNS y cuentas de usuario](/s/wiki-es/doc/sistema-ssh-hostname-dns-y-cuentas-de-usuario-sABItp0rY8) — la visión general
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — qué puede cambiar cada grupo
