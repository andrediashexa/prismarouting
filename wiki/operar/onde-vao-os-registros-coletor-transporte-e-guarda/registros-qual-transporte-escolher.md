# Registros: qual transporte escolher

Esta página compara os três jeitos de os registros do CGNAT saírem da caixa e ajuda você a escolher. Os três podem ficar ligados ao mesmo tempo, e todos são configurados em `nat` > `cgnat`.


:::info
**Em poucas palavras:** para a guarda legal, use **IPFIX sobre TCP** se o coletor lê IPFIX, ou **syslog RFC 5424 sobre TCP** se ele só lê syslog. O UDP pode ficar ao lado, como telemetria.

:::

**IPFIX** é um formato padrão para exportar registros de rede em binário. **Syslog** é o formato de texto que a maioria dos coletores lê.

# Resumo

| Transporte | Serve para | Porta padrão |
|------------|------------|--------------|
| IPFIX sobre UDP | telemetria: sob congestionamento perde registro sem aviso, e não leva a identidade do assinante | 4739         |
| IPFIX sobre TCP | **guarda legal**: transbordo em disco, reenvio na ordem, identidade do assinante no registro | 4739         |
| syslog RFC 5424 sobre TCP | o coletor que só lê syslog, que é a maioria; mesma garantia do IPFIX sobre TCP | 601          |

# IPFIX sobre UDP

* **Comando:** `logging udp <coletor> src <origem> [port <n>]` e `logging enable`.
* **Por onde sai:** pelo contêiner de log, de um socket preso ao endereço `src`. Sai pelo próprio dataplane quando o exportador está numa VRF, quando o contêiner não consegue usar o `src` ou quando ele não está no ar.
* **O que precisa estar certo:** o coletor alcançável a partir do `src`. O `src` é obrigatório: um endereço que o coletor reconheça como desta caixa.

# IPFIX sobre TCP

* **Comando:** `logging tcp <coletor> [port <n>]`.
* **Por onde sai:** pelo Linux da caixa, a partir do contêiner de log (do próprio dataplane, se o contêiner não estiver no ar).
* **O que precisa estar certo:** o coletor alcançável pelas rotas do Linux.

`logging tcp` não conta como destino para `logging enable`. Os dois são caminhos separados, e `enable` liga o de UDP.

# Syslog RFC 5424 sobre TCP

* **Comando:** `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]`.
* **Por onde sai:** pelo Linux da caixa, pelo mesmo caminho do IPFIX sobre TCP.
* **O que precisa estar certo:** o coletor alcançável pelas rotas do Linux, e um número de empresa (PEN) da IANA, obrigatório.

# Firewall nos transportes TCP

Os dois transportes TCP abrem a conexão **a partir da caixa**. O que precisa estar aberto é a porta do coletor, no firewall dele e em qualquer um no caminho. Uma tentativa que falha é repetida a cada 5 segundos.


:::warning
**Guarda legal apenas por UDP é uma guarda com buracos.** Um datagrama perdido é um registro perdido, sem nada na caixa ou no coletor que o denuncie. Perder um `natEvent 17` (a liberação) faz a consulta natural apontar para o assinante errado. Use TCP ou syslog para a guarda; o UDP, se quiser, ao lado.

:::

# Próximo passo

[Registros: o que o coletor precisa guardar](/s/wiki/doc/registros-o-que-o-coletor-precisa-guardar-EEpafDnBH7)
