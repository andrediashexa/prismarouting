# API de gerência: como ligar

Esta página mostra como ligar a API de gerência gRPC da caixa: certificados, conta e endereço. É para quem vai conectar a interface web ou outro sistema à caixa.


:::info
**Em poucas palavras:** a API vem **desligada**. Para ligar você precisa de três coisas: os certificados em `/etc/prisma-routing/api/`, uma conta da caixa com o nome que vai no CN do certificado do cliente, e `api listen-address` na rede de gerência.

:::

# O que é a API

A partir da versão 0.148.4 a caixa oferece uma API de gerência em gRPC (`prisma.v1`), para a interface web e outros sistemas que precisem configurar e ler a caixa sem passar pelo terminal.

Ela **não é um segundo jeito de configurar**. Cada chamada de configuração é a própria VTY trabalhando — o `configure`, as linhas que você digitaria, o `commit check`, o `commit`, o `commit confirmed`, o `rollback` e o `save`. Então uma recusa pela API é a mesma recusa da VTY, com as mesmas palavras, e uma mudança feita pela API aparece no `show running-config`.

Para quem vai escrever o cliente — papéis, serviços, limites, health check e o comportamento numa atualização —, veja [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs).

# Passo 1: os certificados

A API só aceita **TLS mútuo**: a caixa tem o próprio certificado e só atende quem apresentar um certificado de cliente assinado pela autoridade (CA) que você indicar.

Coloque em `/etc/prisma-routing/api/` os arquivos `server.key`, `server.crt` e `clients-ca.crt` (a CA dos clientes). Com OpenSSL, numa máquina qualquer (a chave da CA, `ca.key`, fica fora da caixa):

```sh
# a CA que assina os clientes
openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj "/CN=prisma clients" -keyout ca.key -out ca.crt
# o certificado da caixa, com o endereço que o cliente usa
openssl req -newkey rsa:3072 -nodes -subj "/CN=prisma-api" -keyout server.key -out server.csr
printf 'subjectAltName=IP:192.0.2.166\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile server.ext -out server.crt
# o certificado do cliente: o CN é a conta da caixa que ele usa
openssl req -newkey rsa:3072 -nodes -subj "/CN=webui" -keyout webui.key -out webui.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in webui.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile client.ext -out webui.crt
```

| Onde | Arquivos |
|------|----------|
| na caixa, em `/etc/prisma-routing/api/` | `server.key`, `server.crt` e o `ca.crt` com o nome `clients-ca.crt` |
| no cliente | `ca.crt`, `webui.crt` e `webui.key` |

# Passo 2: a conta

O certificado do cliente diz, no campo CN, **qual conta da caixa** ele é. A chamada tem exatamente as permissões que essa conta tem na VTY:

| A conta | O que pode pela API |
|---------|---------------------|
| `prisma-admin` | configura tudo      |
| `prisma-cgnat` | só o CGNAT          |
| qualquer outra | só lê               |
| uma conta com `operator` | também atualiza, reinicia e desliga a caixa e reinicia o plano de dados |

* Tudo o que ela muda fica registrado no histórico em nome dela.
* Um CN que não é conta da caixa é recusado.
* **O root é recusado** desde a 0.156.4, a menos que `api permit-root yes` esteja configurado. Crie uma conta para o sistema, com `role administrator` se ele configura tudo, em vez de usar o root.

# Passo 3: o endereço

A API escuta **só na rede de gerência**:

```
configure
api enabled yes
api listen-address 192.0.2.166
api port 50051
commit
```

Ligar sem dizer o endereço é recusado no commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

Para desligar, `no api enabled` e `commit`.

# Como saber se deu certo

O cliente, com `ca.crt`, `webui.crt` e `webui.key`, deve conseguir o **health check** padrão do gRPC no endereço e na porta configurados. A API também diz a quem chama qual conta ele é e o papel dela.

# Próximo passo

* [API de gerência: o que ela oferece](/s/wiki/doc/api-de-gerencia-o-que-ela-oferece-IsRJl09ARO)
