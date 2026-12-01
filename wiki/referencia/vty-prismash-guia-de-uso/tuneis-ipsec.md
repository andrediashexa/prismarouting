# Túneis IPsec

Como se configura um túnel IPsec (IKEv2) na caixa, com chave pré-compartilhada ou certificados, como ele encontra uma filial atrás de NAT ou com endereço dinâmico, e o que as telas, o registro de eventos, o SNMP e a API de gerência mostram sobre ele. Para quem vai ligar a caixa a outra caixa, ou a um roteador ou firewall de outro fabricante, por um túnel cifrado e rodar BGP dentro dele.


:::info
Um túnel IPsec é a mesma interface `tun<n>` de um túnel GRE, IPIP ou WireGuard, com `tunnel mode ipsec`. Endereços, VRF, MTU, MSS e roteamento funcionam como na página *Túneis GRE e IPIP*; esta página trata do que é diferente. O túnel é **baseado em rota**: ele é uma interface, e o roteamento decide o que passa por ele.

:::

## Um túnel, do começo ao fim

Na matriz, um túnel para uma filial cujo endereço ela conhece, com chave pré-compartilhada:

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

`preshared-key generate` cria a chave na própria caixa e a mostra **uma vez**, naquele prompt - o outro lado precisa da mesma:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

Do outro lado o túnel é o espelho: `tunnel destination 192.0.2.1` e a mesma chave em `tunnel ipsec preshared-key`.

## As linhas do túnel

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
| `tunnel ipsec ike-proposal <proposta>` | uma suíte do IKE; pode repetir, na ordem de preferência | AES-256-GCM primeiro |
| `tunnel ipsec esp-proposal <proposta>` | uma suíte do ESP; pode repetir; um grupo DH nela liga o PFS | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | segundos entre as renovações da SA do IKE | 14400  |
| `tunnel ipsec sa-lifetime <20-86400>` | segundos entre as renovações das SAs de dados | 3600   |
| `tunnel ipsec dpd <0-3600>` | segundos entre as verificações de par morto; `0` desliga | 10     |
| `tunnel ipsec local-selector <prefixo>`, `remote-selector <prefixo>` | os seletores de tráfego, para um par baseado em política; podem repetir | tudo   |
| `tunnel protection ipsec` | num túnel `tunnel mode gre`: protege o GRE com IPsec | nenhum |
| `no tunnel ipsec ...` | remove a linha |        |

As propostas usam a sintaxe do strongSwan, a mesma de muitos fabricantes: `aes256gcm16-prfsha384-ecp384` é AES-256-GCM, PRF SHA-384 e o grupo DH 20. As que a caixa oferece por padrão, nesta ordem, são `aes256gcm16-prfsha384-ecp384`, `aes256gcm16-prfsha256-ecp256`, `aes256gcm16-prfsha256-modp2048` e `aes256-sha256-modp2048`: AES-256-GCM primeiro, que é a mais barata por pacote, e AES-256-CBC com SHA-256 por último, para um par sem GCM.

**Mudar uma linha** `**tunnel ipsec**` **não derruba a interface**: endereços, rotas e BGP ficam; a SA do IKE daquele túnel é encerrada e negociada de novo com a configuração nova, em poucos segundos.

## As suítes que a caixa recusa

Só AES-GCM, ou AES-CBC com SHA-2, com grupos DH 14, 19, 20 ou maiores. Uma proposta fraca é aceita no prompt e **recusada pelo** `**commit check**`**, dizendo por quê**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

O mesmo vale para DES, MD5, SHA-1, os grupos DH 1, 2, 5 e 22 a 24, cifra nula e ChaCha20-Poly1305, cada um com o motivo; para uma proposta AES-CBC sem SHA-2, uma proposta de IKE sem grupo DH; e para `tunnel ipsec ike-version 1`: o IKEv1 é obsoleto, e a caixa fala só IKEv2.

## Com um par baseado em política

Muitos roteadores e firewalls são configurados por política: protegem só o tráfego entre duas redes definidas (por exemplo `10.20.0.0/24` do lado deles e `10.1.0.0/24` deste). Quando a caixa inicia, ela propõe tudo, e um par desses recusa (`TS_UNACCEPTABLE`). Diga a ele o que a política dele espera:

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

E a rota para a rede do outro lado usa como próximo salto o outro endereço da sub-rede do túnel - que não precisa existir do outro lado:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

O `commit check` recusa uma rota que aponta para o túnel só pelo nome: o plano de dados descartaria tudo o que ela leva.

## Certificados

Um certificado e a sua chave privada **não ficam na configuração**: ficam num repositório da caixa, e o túnel os cita pelo nome. Assim a configuração - e todo backup dela - nunca carrega uma chave privada. O certificado (com a chave) e a CA são colados no prompt, em PEM, terminados por uma linha vazia:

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

* A chave privada nunca aparece em tela nenhuma; `show ipsec pki` diz só que ela está guardada.
* A importação recusa uma chave que não é a do certificado e uma chave cifrada (com senha).
* `ipsec pki delete <nome>` remove um certificado que nenhum túnel usa.
* Restaurar a configuração em outra caixa exige importar os certificados de novo; até lá o `commit check` recusa o túnel que os cita.
* Importar e remover é só para administradores, no prompt e na API.

Um túnel com certificados:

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

## Filial atrás de NAT ou com endereço dinâmico

**A matriz deixa** `**tunnel destination**` **de fora.** O túnel aceita o par que se autenticar, de onde ele vier, e segue o par quando o NAT dele muda de porta ou quando a linha dele muda de endereço. Com vários túneis assim na mesma `tunnel source`, cada um precisa do seu `tunnel ipsec remote-id`: é pela identidade que a caixa escolhe o túnel.

**A filial é quem tem** `**tunnel destination**`: ela inicia, e o NAT dela fica aberto pelos keepalives que a caixa envia a cada 10 segundos.


:::tip
Medido em laboratório, com a filial atrás de um NAT que trocou primeiro de porta e depois de endereço: a matriz seguiu a filial nos dois casos sem ninguém mexer: em 12 segundos depois da troca de porta e em 45 segundos depois da troca de endereço - o tempo até as próximas mensagens do IKE da filial.

:::

## A filial com endereço por DHCP

Na filial, `tunnel source <interface>` faz a origem ser o endereço que aquela interface tiver. Quando a concessão muda o endereço, a caixa reescreve a configuração do IKE com o endereço novo, encerra a SA do IKE e negocia de novo a partir dele; a matriz, sem `tunnel destination`, aceita a filial de onde ela vier. Medido em laboratório: o tráfego voltou 9,5 a 11 segundos depois de o endereço mudar. Sem `tunnel ipsec local-id`, a identidade da filial é o endereço dela e muda junto: na matriz, deixe `remote-id` de fora ou dê à filial um `local-id` fixo.

## Renovação, par morto e reinício

* As SAs são renovadas sozinhas (`ike-lifetime`, `sa-lifetime`). Medido com renovações a cada 30 segundos, nos dois sentidos: no máximo 3 de 600 pings perdidos.
* Com `dpd 10`, um par que parou de responder é dado como morto em cerca de 20 a 35 segundos. Com `tunnel destination`, a caixa tenta de novo sem parar até o par voltar; medido, o túnel voltou 4 segundos depois do caminho.
* Um par que reinicia e negocia de novo é aceito na hora: a SA velha é descartada.

## GRE sobre IPsec

Para um par que espera GRE protegido por IPsec (modo transporte), use um túnel GRE com `tunnel protection ipsec` e as mesmas linhas `tunnel ipsec`:

```
configure
 interface tun2
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel protection ipsec
  tunnel ipsec preshared-key generate
  tunnel ipsec local-id hub-gre
  tunnel ipsec remote-id branch-gre
  ipv4 address 10.255.2.1/30
  exit
 commit
```

* **O GRE protegido nunca sai às claras**: do momento em que é criado até o IKE acordar as SAs - e sempre que ficar sem elas - o que ele levaria é descartado.
* Um túnel IPsec e um GRE sobre IPsec entre as mesmas duas caixas precisam de identidades diferentes (`local-id`, `remote-id`).

## O que as telas mostram

```
prisma> show tunnel tun1
  tun1  ipsec
    source        192.0.2.1
    destination   -: any peer that authenticates
    underlay vrf  0 (default)
    ike           IKEv2, certificate hub, CA lab-ca
    local id      hub.example
    remote id     s.example
    ike proposals aes256gcm16-prfsha384-ecp384 and 3 more
    esp proposals aes256gcm16, aes256-sha256
    lifetimes     IKE 14400 s, CHILD 3600 s, dpd 10 s
    ike sa        ESTABLISHED, 5 s old, rekey in 3 h 55 min
    peer now      192.0.2.3:23391 (behind NAT)
    ike suite     AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384
    child sa      in ca6db95d out cadec115, INSTALLED, 5 s old
                  AES_GCM_16-256, rekey in 55 min
    bytes         in 2228, out 2076 (18 and 20 packets)
    last failure  none recorded
    state         up
    addresses     10.255.1.1/30
    mtu           1400, 1465 on the underlay (65 bytes of ipsec)
    linux         tun4098 tun1
    tcp-mss       not clamped
    encryption    IPsec ESP, AES_GCM_16-256
```

| Linha | O que diz |
|-------|-----------|
| `ike sa` | o estado da SA do IKE, a idade e o tempo até a renovação |
| `peer now` | o endereço e a porta do par como o IKE o vê - aqui, o NAT na frente dele |
| `child sa` | as SAs de dados: os SPIs, o estado, a idade e a suíte |
| `bytes` | o que o plano de dados cifrou e decifrou nessas SAs; uma renovação começa SAs novas do zero |
| `last failure` | a última negociação que falhou neste túnel, nas palavras da caixa |

Entre duas caixas Prisma que têm `tunnel destination` as duas iniciam ao mesmo tempo, e a tela mostra duas SAs do IKE: as duas valem, e é normal.

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

* **A chave pré-compartilhada nunca aparece**: toda tela - `show running-config`, `show configuration`, `show this`, `show configuration compare` - escreve `<set, not shown>`, e a API nunca a devolve.
* **Registro de eventos**: `show log kind ipsec` traz cada SA do IKE estabelecida (com o endereço do par, que é como a matriz fica sabendo de onde a filial veio), cada SA perdida com o motivo, e cada negociação que falhou.
* **SNMP**: a `prIpsecTunnelTable` da PRISMA-ROUTING-MIB tem uma linha por túnel IPsec - o estado da SA do IKE, o par, a idade, as SAs de dados, os bytes e pacotes e a última falha. O template do Zabbix a descobre e abre um problema para um túnel sem SA do IKE.
* **API de gerência**: `ListTunnels` dá o mesmo que o `show tunnel`; o túnel na configuração diz `ike_preshared_key_set`, nunca a chave; `ListIpsecPki`, `ImportIpsecPki` e `DeleteIpsecPki` são o repositório de certificados.

## Numa caixa que também faz CGNAT

O tráfego de um assinante que entra no túnel é traduzido, como em qualquer túnel, a menos que o pool tenha `bypass destination` para a rede do outro lado. `show tunnel` avisa numa caixa com pool.

## O que o `commit check` recusa

| Recusa | Por quê |
|--------|---------|
| `no tunnel ipsec preshared-key or certificate` | o túnel se autentica por chave ou por certificado |
| `both a preshared key and a certificate` | um jeito de se autenticar por túnel |
| `a certificate and no tunnel ipsec ca` | o certificado do par é verificado contra uma CA |
| `a certificate this box does not hold` | importe-o antes com `ipsec pki import` |
| `IKEv1 is refused` | o IKEv1 é obsoleto |
| `3des is refused in an ike-proposal` (e semelhantes) | suítes fracas, com o motivo |
| `tunnel underlay vrf on an IPsec tunnel` | o IKE roda na tabela principal; a WAN precisa estar nela |
| `a route into it with no next hop` | a rota para o túnel precisa do outro endereço da sub-rede dele como próximo salto |
| `an IPsec tunnel already made` | mesma origem, mesmo destino e mesmo `remote-id` de outro túnel |

# Ver também

* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — a interface de túnel, as tabelas, MTU e MSS
* [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox) — o outro túnel cifrado
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — o vizinho
