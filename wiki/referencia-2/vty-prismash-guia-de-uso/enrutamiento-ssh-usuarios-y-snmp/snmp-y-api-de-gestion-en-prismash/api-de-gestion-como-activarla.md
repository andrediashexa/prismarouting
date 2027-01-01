# API de gestión: cómo activarla

Esta página muestra cómo activar la API de gestión gRPC del equipo: certificados, cuenta y dirección. Es para quien va a conectar la interfaz web u otro sistema al equipo.


:::info
**En pocas palabras:** la API viene **desactivada**. Para activarla usted necesita tres cosas: los certificados en `/etc/prisma-routing/api/`, una cuenta del equipo con el nombre que va en el CN del certificado del cliente, y `api listen-address` en la red de gestión.

:::

# Qué es la API

A partir de la versión 0.148.4 el equipo ofrece una API de gestión en gRPC (`prisma.v1`), para la interfaz web y otros sistemas que necesiten configurar y leer el equipo sin pasar por la terminal.

**No es una segunda forma de configurar.** Cada llamada de configuración es la propia VTY trabajando — el `configure`, las líneas que usted escribiría, el `commit check`, el `commit`, el `commit confirmed`, el `rollback` y el `save`. Entonces un rechazo por la API es el mismo rechazo de la VTY, con las mismas palabras, y un cambio hecho por la API aparece en el `show running-config`.

Para quien va a escribir el cliente — roles, servicios, límites, health check y el comportamiento en una actualización —, vea [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu).

# Paso 1: los certificados

La API solo acepta **TLS mutuo**: el equipo tiene su propio certificado y solo atiende a quien presente un certificado de cliente firmado por la autoridad (CA) que usted indique.

Coloque en `/etc/prisma-routing/api/` los archivos `server.key`, `server.crt` y `clients-ca.crt` (la CA de los clientes). Con OpenSSL, en cualquier máquina (la clave de la CA, `ca.key`, queda fuera del equipo):

```sh
# la CA que firma los clientes
openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj "/CN=prisma clients" -keyout ca.key -out ca.crt
# el certificado del equipo, con la dirección que usa el cliente
openssl req -newkey rsa:3072 -nodes -subj "/CN=prisma-api" -keyout server.key -out server.csr
printf 'subjectAltName=IP:192.0.2.166\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile server.ext -out server.crt
# el certificado del cliente: el CN es la cuenta del equipo que usa
openssl req -newkey rsa:3072 -nodes -subj "/CN=webui" -keyout webui.key -out webui.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in webui.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile client.ext -out webui.crt
```

| Dónde | Archivos |
|-------|----------|
| en el equipo, en `/etc/prisma-routing/api/` | `server.key`, `server.crt` y el `ca.crt` con el nombre `clients-ca.crt` |
| en el cliente | `ca.crt`, `webui.crt` y `webui.key` |

# Paso 2: la cuenta

El certificado del cliente dice, en el campo CN, **qué cuenta del equipo** es. La llamada tiene exactamente los permisos que esa cuenta tiene en la VTY:

| La cuenta | Qué puede hacer por la API |
|-----------|----------------------------|
| `prisma-admin` | configura todo             |
| `prisma-cgnat` | solo el CGNAT              |
| cualquier otra | solo lee                   |
| una cuenta con `operator` | también actualiza, reinicia y apaga el equipo y reinicia el plano de datos |

* Todo lo que cambia queda registrado en el historial a su nombre.
* Un CN que no es una cuenta del equipo se rechaza.
* **El root se rechaza** desde la 0.156.4, a menos que esté configurado `api permit-root yes`. Cree una cuenta para el sistema, con `role administrator` si configura todo, en lugar de usar el root.

# Paso 3: la dirección

La API escucha **solo en la red de gestión**:

```
configure
api enabled yes
api listen-address 192.0.2.166
api port 50051
commit
```

Activarla sin indicar la dirección se rechaza en el commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

Para desactivarla, `no api enabled` y `commit`.

# Cómo saber si salió bien

El cliente, con `ca.crt`, `webui.crt` y `webui.key`, debe obtener respuesta al **health check** estándar de gRPC en la dirección y el puerto configurados. La API también le dice a quien llama qué cuenta es y su rol.

# Próximo paso

* [API de gestión: qué ofrece](/s/wiki-es/doc/api-de-gestion-que-ofrece-awLkv6lIOU)
