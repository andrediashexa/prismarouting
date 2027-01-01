# IPsec: telas, monitoramento e recusas

Esta página mostra o que as telas, o registro de eventos, o SNMP e a API dizem sobre um túnel IPsec, o cuidado numa caixa que também faz CGNAT e o que o `commit check` recusa.


:::info
**Em poucas palavras:** `show tunnel tun<n>` dá tudo sobre um túnel; `show ipsec`, um resumo de todos. A chave pré-compartilhada nunca aparece em tela nenhuma.

:::

# Um túnel em detalhe: `show tunnel`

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
| `peer now` | o endereço e a porta do par como o IKE o vê; aqui, o NAT na frente dele |
| `child sa` | as SAs de dados: os SPIs, o estado, a idade e a suíte |
| `bytes` | o que o plano de dados cifrou e decifrou nessas SAs; uma renovação começa SAs novas do zero |
| `last failure` | a última negociação que falhou neste túnel, nas palavras da caixa |

Entre duas caixas Prisma que têm `tunnel destination`, as duas iniciam ao mesmo tempo, e a tela mostra duas SAs do IKE. As duas valem, e é normal.

# Todos os túneis: `show ipsec`

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

# Onde mais acompanhar

| Onde | O que mostra |
|------|--------------|
| `show log kind ipsec` | cada SA do IKE estabelecida (com o endereço do par, que é como a matriz fica sabendo de onde a filial veio), cada SA perdida com o motivo, e cada negociação que falhou |
| SNMP | a `prIpsecTunnelTable` da PRISMA-ROUTING-MIB tem uma linha por túnel IPsec: o estado da SA do IKE, o par, a idade, as SAs de dados, os bytes e pacotes e a última falha. O template do Zabbix a descobre e abre um problema para um túnel sem SA do IKE |
| API de gerência | `ListTunnels` dá o mesmo que o `show tunnel`; o túnel na configuração diz `ike_preshared_key_set`, nunca a chave; `ListIpsecPki`, `ImportIpsecPki` e `DeleteIpsecPki` são o repositório de certificados |

**A chave pré-compartilhada nunca aparece.** Toda tela (`show running-config`, `show configuration`, `show this`, `show configuration compare`) escreve `<set, not shown>`, e a API nunca a devolve.

# Numa caixa que também faz CGNAT


:::warning
O tráfego de um assinante que entra no túnel é traduzido, como em qualquer túnel, a menos que o pool tenha `bypass destination` para a rede do outro lado. `show tunnel` avisa numa caixa com pool.

:::

# O que o `commit check` recusa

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

# Como saber se deu certo

`show ipsec`: cada túnel com `ESTABLISHED` e `-` em `last failure`. Em `show tunnel tun<n>`, `state up` e `bytes` subindo enquanto o tráfego passa.

# Ver também

* [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW): a visão geral
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): o `bypass destination`
