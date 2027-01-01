# IPsec: las líneas del túnel y las suites

Esta página lista cada línea que acepta un túnel IPsec, con su valor por defecto, y las suites de cifrado que el equipo ofrece y rechaza.


:::info
**En pocas palabras:** son obligatorios `tunnel mode ipsec`, `tunnel source` y una forma de autenticación (clave o certificado). El resto tiene valor por defecto. Las suites débiles las rechaza el `commit check`, con el motivo. Cambiar una línea `tunnel ipsec` no tira la interfaz.

:::

# Ejemplo

```
configure
 interface tun0
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel ipsec preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1400
  exit
 commit
```

# Las líneas del túnel

**Extremos y autenticación**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel mode ipsec` | un túnel IPsec | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | la dirección de este extremo, donde escucha el IKE. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguna; obligatoria |
| `tunnel destination <dirección>` | la dirección del otro lado; con ella, este extremo inicia y mantiene el túnel | ninguna: **acepta al par que se autentique**, venga de donde venga |
| `tunnel ipsec preshared-key <clave>` o `generate` | la clave igual en los dos extremos, de 16 a 128 caracteres | ninguna; esta o un certificado |
| `tunnel ipsec certificate <nombre>` | el certificado de este extremo (y su clave privada), por nombre en el almacén del equipo | ninguno     |
| `tunnel ipsec ca <nombre>` | la CA contra la que se verifica el certificado del par | ninguna; obligatoria con certificado |
| `tunnel ipsec local-id <id>` | la identidad que presenta este extremo | la dirección de `tunnel source` |
| `tunnel ipsec remote-id <id>` | la identidad que el par debe presentar | cualquiera  |

**Cifrados y plazos**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel ipsec ike-proposal <propuesta>` | una suite del IKE; puede repetirse, en orden de preferencia | AES-256-GCM primero |
| `tunnel ipsec esp-proposal <propuesta>` | una suite del ESP; puede repetirse; un grupo DH en ella activa el PFS (claves nuevas en cada renovación, independientes de las anteriores) | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | segundos entre renovaciones de la SA del IKE | 14400       |
| `tunnel ipsec sa-lifetime <20-86400>` | segundos entre renovaciones de las SA de datos | 3600        |
| `tunnel ipsec dpd <0-3600>` | segundos entre verificaciones de par muerto; `0` lo desactiva | 10          |

**Casos especiales**

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel ipsec local-selector <prefijo>`, `remote-selector <prefijo>` | los selectores de tráfico, para un par basado en políticas; pueden repetirse | todo        |
| `tunnel protection ipsec` | en un túnel `tunnel mode gre`: protege el GRE con IPsec | ninguno     |
| `no tunnel ipsec ...` | quita la línea |             |

**Cambiar una línea** `**tunnel ipsec**` **no tira la interfaz.** Las direcciones, las rutas y BGP se mantienen. La SA del IKE de ese túnel se cierra y se negocia de nuevo con la configuración nueva, en pocos segundos.

# Las propuestas

Las propuestas usan la sintaxis de strongSwan, la misma de muchos fabricantes: `aes256gcm16-prfsha384-ecp384` es AES-256-GCM, PRF SHA-384 y el grupo DH 20.

Las que el equipo ofrece por defecto, en este orden:


1. `aes256gcm16-prfsha384-ecp384`
2. `aes256gcm16-prfsha256-ecp256`
3. `aes256gcm16-prfsha256-modp2048`
4. `aes256-sha256-modp2048`

AES-256-GCM va primero porque es la más barata por paquete; AES-256-CBC con SHA-256 queda al final, para un par sin GCM.

# Las suites que el equipo rechaza

El equipo acepta solo AES-GCM, o AES-CBC con SHA-2, con grupos DH 14, 19, 20 o mayores. Una propuesta débil se acepta en el prompt y **la rechaza el** `**commit check**`**, diciendo por qué**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

Lo mismo vale, cada uno con su motivo, para:

* DES, MD5, SHA-1;
* los grupos DH 1, 2, 5 y 22 a 24;
* el cifrado nulo y ChaCha20-Poly1305;
* una propuesta AES-CBC sin SHA-2;
* una propuesta de IKE sin grupo DH;
* `tunnel ipsec ike-version 1`: el IKEv1 es obsoleto, y el equipo habla solo IKEv2.

# Próximo paso

[IPsec: certificados](/s/wiki-es/doc/ipsec-certificados-xmHtdooUeI)
