# IPsec: certificados

Esta página mostra como guardar um certificado e uma CA na caixa e usá-los num túnel IPsec, no lugar da chave pré-compartilhada.


:::info
**Em poucas palavras:** o certificado e a chave privada ficam num repositório da caixa, fora da configuração. Você importa com `ipsec pki import`, colando em PEM, e o túnel os cita pelo nome.

:::

**CA** (autoridade certificadora) é quem assina os certificados. A caixa confere o certificado do outro lado contra ela.

# Por que fora da configuração

Um certificado e a sua chave privada **não ficam na configuração**: ficam num repositório da caixa, e o túnel os cita pelo nome. Assim a configuração, e todo backup dela, nunca carrega uma chave privada.

# Importar e conferir

O certificado (com a chave) e a CA são colados no prompt, em PEM, terminados por uma linha vazia:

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

| Comando | O que faz |
|---------|-----------|
| `ipsec pki import ca <nome>` | guarda uma CA |
| `ipsec pki import certificate <nome>` | guarda um certificado com a chave privada dele |
| `show ipsec pki` | lista o que está guardado; da chave privada diz só que ela está guardada |
| `ipsec pki delete <nome>` | remove um certificado que nenhum túnel usa |

* A chave privada nunca aparece em tela nenhuma.
* A importação recusa uma chave que não é a do certificado e uma chave cifrada (com senha).
* Importar e remover é só para administradores, no prompt e na API.


:::warning
**Restaurar a configuração em outra caixa exige importar os certificados de novo.** Até lá, o `commit check` recusa o túnel que os cita.

:::

# Um túnel com certificados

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

* `certificate hub` e `ca lab-ca` citam o que foi importado.
* `local-id` é a identidade que esta ponta apresenta; `remote-id`, a que o outro lado precisa apresentar.
* Sem `tunnel destination`, a caixa aceita o par que se autenticar, de onde vier.

# Próximo passo

[IPsec: par baseado em política e GRE sobre IPsec](/s/wiki/doc/ipsec-par-baseado-em-politica-e-gre-sobre-ipsec-ScxVz03HZo)
