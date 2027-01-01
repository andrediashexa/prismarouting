# IPsec: certificados

Esta página muestra cómo guardar un certificado y una CA en el equipo y usarlos en un túnel IPsec, en lugar de la clave precompartida.


:::info
**En pocas palabras:** el certificado y la clave privada quedan en un almacén del equipo, fuera de la configuración. Usted los importa con `ipsec pki import`, pegándolos en PEM, y el túnel los nombra por su nombre.

:::

**CA** (autoridad certificadora) es quien firma los certificados. El equipo verifica el certificado del otro lado contra ella.

# Por qué fuera de la configuración

Un certificado y su clave privada **no quedan en la configuración**: quedan en un almacén del equipo, y el túnel los nombra por su nombre. Así la configuración, y todo respaldo de ella, nunca lleva una clave privada.

# Importar y verificar

El certificado (con la clave) y la CA se pegan en el prompt, en PEM, terminados por una línea vacía:

```
prisma> ipsec pki import ca lab-ca
prisma> ipsec pki import certificate hub
```

```
prisma> show ipsec pki
  hub  certificate, private key held, not shown
    subject   CN=hub.example
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    1A:12:E7:A2:68:58:FE:16:63:C7:F7:D0:0B:0E:21:E4
              :90:D9:F5:EB:FD:BD:96:1F:EB:79:DD:1E:1F:6E:28:95
  lab-ca  ca
    subject   CN=Lab CA
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    DA:68:C2:50:42:0C:1C:88:63:F0:05:3E:A7:31:23:83
              :C5:44:3C:CB:2B:25:1A:F9:09:54:6F:93:58:9C:80:F7
```

| Comando | Qué hace |
|---------|----------|
| `ipsec pki import ca <nombre>` | guarda una CA |
| `ipsec pki import certificate <nombre>` | guarda un certificado con su clave privada |
| `show ipsec pki` | lista lo que está guardado; de la clave privada solo dice que está guardada |
| `ipsec pki delete <nombre>` | quita un certificado que ningún túnel usa |

* La clave privada nunca aparece en ninguna pantalla.
* La importación rechaza una clave que no es la del certificado y una clave cifrada (con contraseña).
* Importar y quitar es solo para administradores, en el prompt y en la API.


:::warning
**Restaurar la configuración en otro equipo exige importar de nuevo los certificados.** Hasta entonces, el `commit check` rechaza el túnel que los nombra.

:::

# Un túnel con certificados

```
configure
 interface tun1
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel ipsec certificate hub
  tunnel ipsec ca lab-ca
  tunnel ipsec local-id hub.example
  tunnel ipsec remote-id branch1.example
  ipv4 address 10.255.1.1/30
  mtu 1400
  exit
 commit
```

* `certificate hub` y `ca lab-ca` nombran lo que se importó.
* `local-id` es la identidad que presenta este extremo; `remote-id`, la que debe presentar el otro lado.
* Sin `tunnel destination`, el equipo acepta al par que se autentique, venga de donde venga.

# Próximo paso

[IPsec: par basado en políticas y GRE sobre IPsec](/s/wiki-es/doc/ipsec-par-basado-en-politicas-y-gre-sobre-ipsec-sXFFh8ELgf)
