# Interfaz: dirección por PPPoE

Esta página muestra cómo el equipo marca una sesión PPPoE en un enlace de proveedor. Es el caso de una ONT o de un módem en modo bridge delante del equipo.


:::info
**En pocas palabras:** `ipv4 address pppoe`, más usuario y contraseña, hace que el equipo marque solo en esa interfaz. La sesión trae la dirección, la ruta por defecto y los servidores DNS, como una concesión DHCP. El equipo vuelve a marcar solo cuando la sesión cae.

:::

# Ejemplo

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <la contraseña que dio el proveedor>
 pppoe default-route distance 10
 exit
```

* `ipv4 address pppoe` activa la marcación en esta interfaz.
* `pppoe username` y `pppoe password` son el login que dio el proveedor.
* `pppoe default-route distance 10` le da a la ruta por defecto de la sesión la distancia 10.

# Los comandos

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `ipv4 address pppoe` | La IPv4 de la interfaz, la ruta por defecto y los servidores DNS del equipo vienen de una sesión PPPoE que el equipo marca en ella | ninguno     |
| `pppoe username <nombre>` | El nombre que autentica el concentrador (PAP o CHAP, el que pida) | ninguno; obligatorio |
| `pppoe password <contraseña>` | La contraseña. No vuelve a aparecer en ninguna pantalla | ninguno; obligatorio |
| `pppoe service-name <nombre>` | Marca solo con un concentrador que ofrezca ese servicio | cualquiera  |
| `pppoe default-route distance <1-255>` | La distancia de la ruta por defecto que da la sesión, frente a cualquier otra ruta a 0.0.0.0/0 | 254: cualquier ruta configurada gana |
| `no ipv4 address pppoe` | Deja de marcar y quita todas las líneas `pppoe` de la interfaz |             |

El **concentrador** es el equipo del proveedor que atiende la sesión PPPoE.

# Lo que trae la sesión

| Qué | Cómo queda |
|-----|------------|
| **La dirección** | En una interfaz de sesión del propio equipo (`pppoe-client0`), y en su par en Linux, para que el enrutamiento la vea |
| **La ruta por defecto** | Por esa interfaz, con la distancia de `pppoe default-route distance`. Con un segundo enlace por DHCP o PPPoE a una distancia mayor, el tráfico pasa a él solo mientras la sesión está caída, y vuelve cuando ella vuelve |
| **Los servidores DNS** | Los que dio el concentrador, cuando esa ruta es la preferida y `dns server` no está configurado |

El equipo vuelve a marcar solo: después de que el concentrador reinicia, cuando la sesión cae y en cada arranque.

# La contraseña y lo que se guarda

* La contraseña se guarda como una clave IPsec. `show running-config` muestra `pppoe password <set, not shown>`.
* El archivo guardado tiene la contraseña, para que el equipo vuelva a marcar después de un reinicio.
* La dirección de la sesión no es configuración y no se guarda.
* Un túnel puede seguir esa dirección: `tunnel source enp3s0` toma la dirección que dio la sesión.

# Lo que rechaza el commit

El `commit check` rechaza:

* una interfaz que marca y además tiene IPv4 escrita o por DHCP;
* una interfaz sin usuario o sin contraseña;
* una interfaz que es también interfaz de acceso del servidor PPPoE (`pppoe` > `interface`);
* una interfaz en una VRF.

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

El servidor PPPoE puede correr en el mismo equipo, en otra interfaz.

# Lo que se midió

En laboratorio, contra un concentrador PPPoE, con PAP y con CHAP:

* la sesión llevó tráfico 9 a 11 segundos después del `commit`;
* con el concentrador reiniciado, el equipo volvió a marcar solo, y el tráfico volvió 9 a 12 segundos después de que cayó;
* con el concentrador caído, la ruta por defecto pasó al enlace DHCP en menos de 2 segundos, y volvió a la sesión cuando volvió el concentrador: en 4 segundos, o hasta unos 20 cuando el equipo estaba entre dos intentos.

# Cómo saber si salió bien

`show pppoe client` muestra cada interfaz que marca:

```
prisma> show pppoe client
  enp3s0  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

| Campo | Qué significa |
|-------|---------------|
| `up`, junto al nombre | La sesión está levantada |
| `session` | El número de sesión y la MAC del concentrador |
| `address` | La dirección que recibió el equipo y la del otro lado (`peer`) |
| `interface` | La interfaz de sesión, la distancia de la ruta por defecto y si es la preferida (`preferred`) |
| `resolvers` | Los servidores DNS que dio el concentrador |
| `up for` | Cuánto tiempo lleva la sesión levantada |
| `username` | El usuario que marcó |
| `followed by` | Los túneles que siguen la dirección de la sesión |

**Cuando la sesión no levanta, la pantalla dice por qué**, en las palabras del protocolo:

* una contraseña incorrecta aparece como `last failure  PAP authentication failed`;
* un concentrador que no responde aparece como `Timeout waiting for PADO packets`.

También ayudan:

* `show interface <nombre>` tiene una línea `pppoe`;
* `show log kind pppoe-client` registra cada sesión que levanta, cada una perdida y cada rechazo.

# Próximo paso

* [Interfaz: el nombre en Linux (linux-name)](/s/wiki-es/doc/interfaz-el-nombre-en-linux-linux-name-20dqTtMLQ9) — cómo ve el enrutamiento cada puerto
