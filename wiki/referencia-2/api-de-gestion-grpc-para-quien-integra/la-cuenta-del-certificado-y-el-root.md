# La cuenta del certificado y el root

Esta página explica cómo decide el equipo quién es el cliente de la API, y por qué el root se rechaza por defecto.


:::info
**En pocas palabras:** el **CN** del certificado del cliente es el nombre de una cuenta del equipo, y cada llamada corre como esa cuenta. Cree una cuenta dedicada por sistema. El root (cualquier cuenta con uid 0) solo pasa con `api permit-root yes`.

:::

# Cómo el certificado se convierte en una cuenta

El **Common Name (CN)** del certificado del cliente es el nombre de una cuenta del equipo. Cada llamada corre **como esa cuenta**, en un proceso propio que ya asumió su uid y sus grupos antes de abrir la VTY.

Cree una cuenta dedicada para cada sistema que integra (`user <nome>` en la VTY), con el rol que necesita y nada más.

| Situación | Qué pasa |
|-----------|----------|
| Un CN que no es un nombre de cuenta válido, o más de un CN | La llamada se rechaza con `UNAUTHENTICATED` |
| Un CN que no es una cuenta de este equipo | Se rechaza de entrada con `UNAUTHENTICATED`, diciendo que el CN no nombra ninguna cuenta del equipo (desde la 0.156.4; antes, la llamada volvía `UNAVAILABLE`, como si el equipo tuviera un problema) |
| CN `root`, o cualquier cuenta con uid 0 | Se rechaza con `UNAUTHENTICATED`, diciendo que solo pasa con `api permit-root yes` (desde la 0.156.4) |
| Rol u `operator` dado o quitado a la cuenta | Vale ya en la llamada siguiente. Una candidata abierta antes del cambio pasa a leerse como expirada, para que ningún commit corra con derechos que la cuenta ya no tiene |
| Un sistema que debe perder el acceso | El equipo no consulta una lista de revocación: el certificado vale mientras la CA lo haya firmado y no expire. Para cortarlo, elimine la cuenta del equipo, o quítele el rol para dejarla solo de lectura |

# Por qué se rechaza el root

La VTY no deja que nadie actúe como root por el nombre: el root no recibe `operator`, y `no user root` se rechaza. Y un certificado es un archivo, más fácil de copiar que una sesión de shell.

El rechazo es **por el uid, no por el nombre**: una cuenta alias con uid 0 se rechaza de la misma forma.

El camino correcto es una cuenta propia para el sistema, con `role administrator` (el grupo `prisma-admin`) si configura todo. Hace por la API todo lo que un administrador hace en el prompt, y el historial de revisiones muestra el nombre del sistema, no "root".

# Cuándo se necesita el root

El root guarda algo que ninguna otra cuenta tiene: los archivos del sistema que la VTY cambia por puertas exclusivas del root. Son estos:

* los resolvedores del `dns server`;
* las configuraciones del SSH;
* la configuración del agente SNMP;
* los usuarios SNMPv3;
* las claves de otra cuenta.

Un integrador que necesita eso por la API activa `api permit-root yes`; `no api permit-root` vuelve a rechazarlo.

* El servidor lee el cambio en la llamada siguiente, sin reiniciar.
* Cambiar solo esto no corta las conexiones abiertas.
* Esta configuración se lee y se escribe como línea (`Edit`, `GetRunning`): la lectura en campos del bloque `api` no la trae.

# Próximo paso

* [Roles: quién puede llamar a qué](/s/wiki-es/doc/roles-quien-puede-llamar-a-que-dI8xnuEN6y)
