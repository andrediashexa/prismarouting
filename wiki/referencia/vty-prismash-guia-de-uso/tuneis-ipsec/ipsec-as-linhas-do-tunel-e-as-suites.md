# IPsec: as linhas do túnel e as suítes

Esta página lista cada linha que um túnel IPsec aceita, com o padrão, e as suítes de cifra que a caixa oferece e recusa.


:::info
**Em poucas palavras:** obrigatórios são `tunnel mode ipsec`, `tunnel source` e uma forma de autenticação (chave ou certificado). O resto tem padrão. Suítes fracas são recusadas pelo `commit check`, com o motivo. Mudar uma linha `tunnel ipsec` não derruba a interface.

:::

# Exemplo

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

# As linhas do túnel

**Pontas e autenticação**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel mode ipsec` | um túnel IPsec | nenhum; obrigatório |
| `tunnel source <endereço\|interface>` | o endereço desta ponta, onde o IKE escuta. Com o nome de uma interface, a origem é o endereço que ela tiver. | nenhum; obrigatório |
| `tunnel destination <endereço>` | o endereço do outro lado; com ele, esta ponta inicia e mantém o túnel | nenhum: **aceita o par que se autenticar**, de onde vier |
| `tunnel ipsec preshared-key <chave>` ou `generate` | a chave igual nas duas pontas, de 16 a 128 caracteres | nenhuma; esta ou um certificado |
| `tunnel ipsec certificate <nome>` | o certificado desta ponta (e a chave privada dele), pelo nome no repositório da caixa | nenhum |
| `tunnel ipsec ca <nome>` | a CA contra a qual o certificado do par é verificado | nenhuma; obrigatória com certificado |
| `tunnel ipsec local-id <id>` | a identidade que esta ponta apresenta | o endereço de `tunnel source` |
| `tunnel ipsec remote-id <id>` | a identidade que o par precisa apresentar | qualquer uma |

**Cifras e prazos**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel ipsec ike-proposal <proposta>` | uma suíte do IKE; pode repetir, na ordem de preferência | AES-256-GCM primeiro |
| `tunnel ipsec esp-proposal <proposta>` | uma suíte do ESP; pode repetir; um grupo DH nela liga o PFS (chaves novas a cada renovação, independentes das anteriores) | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | segundos entre as renovações da SA do IKE | 14400  |
| `tunnel ipsec sa-lifetime <20-86400>` | segundos entre as renovações das SAs de dados | 3600   |
| `tunnel ipsec dpd <0-3600>` | segundos entre as verificações de par morto; `0` desliga | 10     |

**Casos especiais**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel ipsec local-selector <prefixo>`, `remote-selector <prefixo>` | os seletores de tráfego, para um par baseado em política; podem repetir | tudo   |
| `tunnel protection ipsec` | num túnel `tunnel mode gre`: protege o GRE com IPsec | nenhum |
| `no tunnel ipsec ...` | remove a linha |        |

**Mudar uma linha** `**tunnel ipsec**` **não derruba a interface.** Endereços, rotas e BGP ficam. A SA do IKE daquele túnel é encerrada e negociada de novo com a configuração nova, em poucos segundos.

# As propostas

As propostas usam a sintaxe do strongSwan, a mesma de muitos fabricantes: `aes256gcm16-prfsha384-ecp384` é AES-256-GCM, PRF SHA-384 e o grupo DH 20.

As que a caixa oferece por padrão, nesta ordem:


1. `aes256gcm16-prfsha384-ecp384`
2. `aes256gcm16-prfsha256-ecp256`
3. `aes256gcm16-prfsha256-modp2048`
4. `aes256-sha256-modp2048`

AES-256-GCM vem primeiro porque é a mais barata por pacote; AES-256-CBC com SHA-256 fica por último, para um par sem GCM.

# As suítes que a caixa recusa

A caixa aceita só AES-GCM, ou AES-CBC com SHA-2, com grupos DH 14, 19, 20 ou maiores. Uma proposta fraca é aceita no prompt e **recusada pelo** `**commit check**`**, dizendo por quê**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

O mesmo vale, cada um com o motivo, para:

* DES, MD5, SHA-1;
* os grupos DH 1, 2, 5 e 22 a 24;
* cifra nula e ChaCha20-Poly1305;
* uma proposta AES-CBC sem SHA-2;
* uma proposta de IKE sem grupo DH;
* `tunnel ipsec ike-version 1`: o IKEv1 é obsoleto, e a caixa fala só IKEv2.

# Próximo passo

[IPsec: certificados](/s/wiki/doc/ipsec-certificados-kxkGeH1dKY)
