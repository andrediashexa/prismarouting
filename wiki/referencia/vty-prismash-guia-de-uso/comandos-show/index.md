# Comandos show

Esta página ajuda você a achar o comando `show` do `prismash` que responde a pergunta que você tem na mão. Ela serve para quem opera a caixa: a partir daqui, cada grupo de comandos tem uma página curta, com a saída e como lê-la.


:::info
**Em poucas palavras:** os comandos `show` funcionam nos modos operacional **e** de configuração, em qualquer nível. Qualquer `show` aceita filtros depois de `|`. Comece pela tabela "O que olhar primeiro" e siga para a página do comando.

:::

# Um exemplo

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

* `Admin` é o que alguém configurou; `Link` é o que o cabo está fazendo.
* `enp1s0` está up/up: normal.
* `enp2s0` está up/down: a configuração está de pé, e o problema é o cabo, o transceiver ou o outro lado. A última linha diz isso por você.

# O que olhar primeiro

| Sintoma | Comando |
|---------|---------|
| "assinante sem internet" | `show cgnat subscriber <ip-interno>` |
| "pacotes sumindo" | `show cgnat drops` |
| "a rota está lá e o tráfego não passa" | `show route verbose` |
| "de quem era esse IP:porta?" | `show cgnat translation <ip> <porta>` |
| "o pool vai encher?" | `show cgnat top` |
| "o coletor está recebendo?" | `show cgnat logging` |
| "o que mudou aqui?" | `show cgnat history` |
| "o que eu estou prestes a aplicar?" | `show configuration compare` |
| "essa porta caiu ou alguém deu shutdown?" | `show interface terse` |
| "para que serve essa porta?" | `show interface description` |
| "o dataplane não tem interface nenhuma" | `show hardware` |
| "o enlace está cheio?" | `show interface utilization <nome>` |
| "quanta luz está chegando? erros de CRC?" | `show interface <nome> transceiver` |
| "a sessão BFD caiu?" | `show bfd peers` |
| "o que aconteceu nesta caixa?" | `show log` |

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [show cgnat: as perguntas do CGNAT](/s/wiki/doc/show-cgnat-as-perguntas-do-cgnat-k91qbh2XA2) | Tudo sobre um assinante, os descartes, os pools, os ALGs e os encaminhamentos de porta |
| [show cgnat translation: de quem era o IP e a porta](/s/wiki/doc/show-cgnat-translation-de-quem-era-o-ip-e-a-porta-3HQsilbbQe) | Quem estava atrás de um IP público e porta, agora ou num instante passado, e quanto a resposta vale como prova |
| [show route: a tabela que encaminha](/s/wiki/doc/show-route-a-tabela-que-encaminha-L2wSG2aCfK) | O que a caixa realmente faz com um pacote, e onde o dataplane e o roteamento discordam |
| [show this e show configuration: o que está configurado](/s/wiki/doc/show-this-e-show-configuration-o-que-esta-configurado-YfN7s6PKYv) | A configuração do nível em que você está, e o que a caixa conferiu ou só repassou |
| [show bgp, ospf e isis: a adjacência e o que chegou a encaminhar](/s/wiki/doc/show-bgp-ospf-e-isis-a-adjacencia-e-o-que-chegou-a-encaminhar-5i1cSGx8fh) | As sessões de roteamento e quantos prefixos delas estão na tabela que encaminha |
| [show mpls: LDP, rótulos e RSVP-TE](/s/wiki/doc/show-mpls-ldp-rotulos-e-rsvp-te-evMEJBPaSr) | Se o MPLS está de pé, os rótulos e os caminhos RSVP-TE |
| [show flowspec: as regras FlowSpec](/s/wiki/doc/show-flowspec-as-regras-flowspec-a7jv2iof5f) | As regras que os vizinhos mandaram e o que a caixa fez com cada uma |
| [Filtrar e paginar a saída de um show](/s/wiki/doc/filtrar-e-paginar-a-saida-de-um-show-7irrhKPxZv) | Como filtrar com a barra vertical e como andar numa saída maior que a tela |
| [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) | As portas, os contadores, o MTU, as VRFs e os papéis de cada interface |
| [show hardware e show version: as placas e as versões](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m) | As placas, o que o kernel reconhece, as versões e os daemons de pé |
| [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) | O restante dos `show` do modo operacional |
| [show log: o que aconteceu na caixa](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) | O registro de eventos, os tipos e como filtrar |

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — estes comandos aplicados a um problema real
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o que responde pelo passado
