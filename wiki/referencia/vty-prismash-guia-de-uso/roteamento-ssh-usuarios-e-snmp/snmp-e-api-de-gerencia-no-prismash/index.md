# SNMP e API de gerência no prismash

Esta página reúne as duas formas de outros sistemas lerem a caixa: o agente **SNMP** (para o seu NMS, como o Zabbix) e a **API de gerência gRPC** (para a interface web e integrações). Ela faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).


:::info
**Em poucas palavras:** o SNMP é somente leitura e vem desligado; ligue com uma comunidade ou um usuário v3 e um endereço de escuta que o NMS alcance. A API vem desligada; ela precisa de certificados (TLS mútuo), de uma conta da caixa e de um endereço da rede de gerência.

:::

# Os termos

* **SNMP** é o protocolo com que sistemas de monitoramento (NMS) consultam contadores de equipamentos. **MIB** é o "dicionário" do que a caixa responde.
* **gRPC** é um protocolo de API. Aqui ele é usado com **TLS mútuo**: a caixa e o cliente se identificam por certificado.

# Por onde começar

Para pôr a caixa no NMS, comece por [SNMP: o agente e os usuários v3](/s/wiki/doc/snmp-o-agente-e-os-usuarios-v3-Z9d3bRCpid). Para ligar a API, por [API de gerência: como ligar](/s/wiki/doc/api-de-gerencia-como-ligar-YPqoOyhGcw).

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [SNMP: o agente e os usuários v3](/s/wiki/doc/snmp-o-agente-e-os-usuarios-v3-Z9d3bRCpid) | Cada comando `snmp`, os padrões, SNMPv3 e os arquivos para o NMS |
| [Política de roteamento: o que a VTY confere](/s/wiki/doc/politica-de-roteamento-o-que-a-vty-confere-yGZG5dl8ao) | Como a VTY confere prefix-lists e route-maps, e o que `commit complete` passou a significar |
| [API de gerência: como ligar](/s/wiki/doc/api-de-gerencia-como-ligar-YPqoOyhGcw) | Os certificados, a conta e o endereço |
| [API de gerência: o que ela oferece](/s/wiki/doc/api-de-gerencia-o-que-ela-oferece-IsRJl09ARO) | O que a API lê, escreve e acompanha ao vivo, versão a versão |

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — o que o agente SNMP responde
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — papéis, serviços, limites e health check
