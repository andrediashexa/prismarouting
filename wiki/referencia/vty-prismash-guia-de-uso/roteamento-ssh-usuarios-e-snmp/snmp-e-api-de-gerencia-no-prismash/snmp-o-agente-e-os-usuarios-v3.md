# SNMP: o agente e os usuários v3

Esta página lista os comandos do agente SNMP da caixa, os padrões e como criar usuários SNMPv3. É para quem vai pôr a caixa no NMS.


:::info
**Em poucas palavras:** o agente é **somente leitura por construção**. Por padrão ele está desligado e escuta só em `127.0.0.1`. Ligue com `snmp enabled yes`, dê um `listen-address` que o NMS alcance e uma comunidade v2c ou um usuário v3.

:::

# Exemplo

```
configure
 snmp enabled yes|no
 snmp listen-address <endereço> [<endereço> ...]
 snmp port <1-65535>
 snmp enterprise-number <1-4294967295>
 snmp community <string>
 snmp trap-host <endereço> community <string> [inform]
 no snmp enabled|listen-address|port|enterprise-number
 no snmp community <string>
 no snmp trap-host <endereço>
```

Para responder em IPv4 e IPv6 ao mesmo tempo, liste os dois endereços na mesma linha, separados por espaço:

```
snmp listen-address 192.0.2.166 2001:db8:1000:6::166
```

O `api listen-address` aceita a lista do mesmo jeito.

# Os comandos e os padrões

| Comando | O que define | Padrão |
|---------|--------------|--------|
| `snmp enabled` | roda o agente ou não | `no`   |
| `snmp listen-address` | um ou mais endereços de escuta, IPv4 e IPv6 | `127.0.0.1` |
| `snmp port` | porta UDP    | `161`  |
| `snmp enterprise-number` | o número sob o qual a MIB do Prisma é servida; `no snmp enterprise-number` volta ao do produto | `67033`, o número do Prisma na IANA |
| `snmp community` | uma comunidade SNMPv2c, somente leitura; pode haver mais de uma | nenhuma |
| `snmp trap-host` | para onde mandar as notificações: o endereço, a comunidade e, com `inform`, notificação confirmada em vez de trap; um por endereço, e digitar o mesmo endereço de novo substitui | nenhum |

`no snmp <ajuste>` volta o ajuste ao padrão da tabela.

* Com o padrão `127.0.0.1`, o agente só responde de dentro da caixa. Para o NMS alcançá-lo, `listen-address` precisa ser um endereço que ele alcança.
* Escutar em `0.0.0.0` ou `::` não é o caminho: abriria o serviço também nas interfaces do dataplane, inclusive as públicas.
* O agente responde **SNMPv2c e SNMPv3**, nunca v1. Uma comunidade só vale em v2c, que é a versão com os contadores de 64 bits que as interfaces e a MIB do produto usam.
* **Ligar o agente sem comunidade e sem usuário v3 é recusado**: seria um agente que ninguém consegue consultar.
* A comunidade e as senhas dos usuários v3 aparecem como `<set, not shown>` em `show configuration`.
* Não existe caminho de escrita para desabilitar: o agente só lê.


:::info
A MIB do Prisma é servida sob o número do produto na IANA, **67033**, sem nada a configurar (desde a 0.149.13). `snmp enterprise-number <número>` a serve sob o número da sua organização; veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

:::

# Usuários SNMPv3

O SNMPv3 usa usuário e senha, com autenticação e criptografia, em vez de comunidade.

```
configure
 snmp-user <nome>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

| Comando (em `snmp-user <nome>`) | O que define |
|-------------------------------|--------------|
| `auth <sha\|md5> <passphrase>` | a autenticação do usuário |
| `priv <aes\|des> <passphrase>` | a privacidade (criptografia) do usuário |

O agente só atende um usuário v3 com autenticação **e** privacidade: configure os dois, `auth` e `priv`.

# Arquivos para o NMS

A caixa entrega os próprios arquivos:

| Comando | O que imprime |
|---------|---------------|
| `show snmp mib` | a PRISMA-ROUTING-MIB já sob o número de empresa da caixa, para carregar no NMS |
| `show snmp zabbix-template` | um template do Zabbix 7.0 com o mesmo número, para importar: os itens, os gatilhos e um item para cada notificação que a caixa manda |

# Como saber se deu certo

Do NMS, consulte a caixa pelo endereço do `listen-address`, com a comunidade (v2c) ou o usuário (v3) que você configurou.

# Próximo passo

* [Política de roteamento: o que a VTY confere](/s/wiki/doc/politica-de-roteamento-o-que-a-vty-confere-yGZG5dl8ao)
