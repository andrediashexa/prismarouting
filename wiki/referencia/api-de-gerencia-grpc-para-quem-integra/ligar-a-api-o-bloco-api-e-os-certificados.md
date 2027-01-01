# Ligar a API: o bloco api e os certificados

Esta página mostra como ligar a API na VTY e quais certificados a caixa precisa ter.


:::info
**Em poucas palavras:** são três coisas: os certificados no disco da caixa, a conta que o cliente vai ser, e o bloco `api` na configuração. Sem `listen-address`, o `commit` recusa.

:::

# O bloco `api`

| Comando | Padrão | O que faz |
|---------|--------|-----------|
| `api enabled yes` | `no`   | Serve a API. Sem `listen-address`, o commit recusa |
| `api listen-address <endereço> [<endereço> ...]` | nenhum | O endereço de gerência onde escutar; aceita uma lista, IPv4 e IPv6 juntos, desde a 0.151.8 |
| `api port <1-65535>` | `50051` | A porta TCP |
| `api permit-root yes` | `no`   | Atende um certificado que nomeia o root; desde a 0.156.4, sem isso ele é recusado (veja [A conta do certificado e o root](/s/wiki/doc/a-conta-do-certificado-e-o-root-ABne6uchFn)) |
| `no api enabled` | —      | Desliga   |
| `no api listen-address` | —      | Tira o endereço |
| `no api port` | —      | Volta a 50051 |
| `no api permit-root` | —      | Volta a recusar o root |

Exemplo:

```
configure
api enabled yes
api listen-address 192.0.2.10 2001:db8:6::10
commit
```

Ligar sem endereço é recusado no commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

* O `listen-address` completa com `?` os endereços da própria caixa. Use os de gerência, porque a API pertence à rede de gerência.
* Com a gerência numa VRF própria (desde a 0.152.4), a API continua alcançável pelo gateway da gerência.

# Os certificados

Não há token nem senha na API: **a identidade é o certificado do cliente**.

| Arquivo na caixa, em `/etc/prisma-routing/api/` | O que é |
|-----------------------------------------------|---------|
| `server.key`, `server.crt`                    | O certificado da caixa. O nome que o cliente confere precisa estar nele (o `subjectAltName` com o endereço discado, ou o nome que o cliente passa como autoridade) |
| `clients-ca.crt`                              | A **CA** (a autoridade que assina certificados) dos clientes. Só quem apresentar um certificado assinado por ela é atendido |

* O servidor não sobe sem os três arquivos.
* Ele recusa o handshake de um cliente sem certificado, inclusive para o health check.
* A chave da CA fica **fora** da caixa.

Os comandos `openssl` para gerar a CA, o certificado da caixa e um de cliente estão em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# Próximo passo

* [A conta do certificado e o root](/s/wiki/doc/a-conta-do-certificado-e-o-root-ABne6uchFn)
