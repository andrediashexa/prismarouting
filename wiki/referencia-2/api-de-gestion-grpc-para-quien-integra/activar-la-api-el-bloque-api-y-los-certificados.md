# Activar la API: el bloque api y los certificados

Esta página muestra cómo activar la API en la VTY y qué certificados necesita tener el equipo.


:::info
**En pocas palabras:** son tres cosas: los certificados en el disco del equipo, la cuenta que va a ser el cliente, y el bloque `api` en la configuración. Sin `listen-address`, el `commit` lo rechaza.

:::

# El bloque `api`

| Comando | Predeterminado | Qué hace |
|---------|----------------|----------|
| `api enabled yes` | `no`           | Sirve la API. Sin `listen-address`, el commit lo rechaza |
| `api listen-address <endereço> [<endereço> ...]` | ninguno        | La dirección de gestión donde escuchar; acepta una lista, IPv4 e IPv6 juntos, desde la 0.151.8 |
| `api port <1-65535>` | `50051`        | El puerto TCP |
| `api permit-root yes` | `no`           | Atiende un certificado que nombra al root; desde la 0.156.4, sin esto se rechaza (vea [La cuenta del certificado y el root](/s/wiki-es/doc/la-cuenta-del-certificado-y-el-root-i7zxa185oK)) |
| `no api enabled` | —              | Desactiva |
| `no api listen-address` | —              | Quita la dirección |
| `no api port` | —              | Vuelve a 50051 |
| `no api permit-root` | —              | Vuelve a rechazar al root |

Ejemplo:

```
configure
api enabled yes
api listen-address 192.0.2.10 2001:db8:6::10
commit
```

Activarla sin dirección se rechaza en el commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

* El `listen-address` completa con `?` las direcciones del propio equipo. Use las de gestión, porque la API pertenece a la red de gestión.
* Con la gestión en una VRF propia (desde la 0.152.4), la API sigue siendo alcanzable por el gateway de gestión.

# Los certificados

No hay token ni contraseña en la API: **la identidad es el certificado del cliente**.

| Archivo en el equipo, en `/etc/prisma-routing/api/` | Qué es |
|---------------------------------------------------|--------|
| `server.key`, `server.crt`                        | El certificado del equipo. El nombre que verifica el cliente tiene que estar en él (el `subjectAltName` con la dirección marcada, o el nombre que el cliente pasa como autoridad) |
| `clients-ca.crt`                                  | La **CA** (la autoridad que firma certificados) de los clientes. Solo se atiende a quien presente un certificado firmado por ella |

* El servidor no arranca sin los tres archivos.
* Rechaza el handshake de un cliente sin certificado, incluso para el health check.
* La clave de la CA queda **fuera** del equipo.

Los comandos `openssl` para generar la CA, el certificado del equipo y uno de cliente están en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# Próximo paso

* [La cuenta del certificado y el root](/s/wiki-es/doc/la-cuenta-del-certificado-y-el-root-i7zxa185oK)
