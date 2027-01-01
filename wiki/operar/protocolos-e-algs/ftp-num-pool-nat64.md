# FTP num pool NAT64

Esta página explica o único ALG de um pool NAT64, o de FTP, que vem desligado e você liga só onde precisa.


:::info
**Em poucas palavras:** num pool NAT64 (assinante só com IPv6, servidor só com IPv4), o login FTP funciona mas toda listagem trava. O `alg ftp` do pool NAT64 traduz os comandos entre as duas metades. Os outros quatro ALGs são recusados num pool NAT64.

:::

# O problema

Num [pool NAT64](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) o assinante só tem IPv6 e o servidor só tem IPv4. O cliente IPv6 fala `EPSV` e `EPRT` (não tem outra coisa para falar), e muito servidor IPv4 antigo só entende `PASV` e `PORT`. O login funciona e toda listagem trava.

# O que o ALG traduz

O `alg ftp` de um pool NAT64 é o ALG da RFC 6384, que traduz entre as duas metades:

| O cliente manda | O servidor recebe | O cliente recebe de volta |
|-----------------|-------------------|---------------------------|
| `EPSV`          | `PASV`            | a resposta `227` do servidor reescrita como `229`, só com a porta |
| `EPRT` com o próprio endereço IPv6 | `PORT` com o endereço público e uma porta do bloco do assinante | a resposta do servidor    |
| `EPSV ALL`, ou `EPSV` com outro protocolo | um `NOOP`, no lugar | `504` ou `522`, respondidos pela caixa |
| `ALGS STATUS64`, `ENABLE64`, `DISABLE64` | um `NOOP`, no lugar | `216`, com o estado da tradução |

Depois de um `AUTH` que o servidor aceita, a caixa não traduz mais nada naquela conexão: o canal de controle passou a ser TLS.

# Ligar o ALG

O ALG **vem desligado**, ao contrário dos ALGs de um pool IPv4. A própria RFC 6384 recomenda ligar só onde precisa, porque com ele o `EPSV` de um servidor que entenderia o `EPSV` vira `PASV` à toa.

Ligue no pool NAT64 que atende assinantes com esse problema. Um pool NAT64 fica em `nat` > `nat64`, ao lado de `cgnat`, e não dentro dele:

```
configure
 nat
  nat64
   pool v6
    alg ftp on
    exit
   exit
  exit
 commit
```

# Os outros quatro são recusados

**Os outros quatro ALGs são recusados num pool NAT64**, para sempre, cada um pelo nome no `commit check`:

* **RTSP e SIP** carregam endereços no SDP, e nenhuma RFC traduz isso entre IPv6 e IPv4. Para o SIP, a RFC 6157 usa ICE e relay, não um tradutor reescrevendo o corpo.
* **O GRE do PPTP e o ESP** não são protocolos que o NAT64 com estado carrega.

O IPsec atravessa NAT64 como NAT-T, em UDP 4500, sem ALG nenhum.

# Como saber se deu certo

O assinante IPv6 consegue listar diretórios no servidor FTP IPv4 antigo, e não só fazer login.

# Ver também

* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) — a visão geral
* [NAT64: assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd)
