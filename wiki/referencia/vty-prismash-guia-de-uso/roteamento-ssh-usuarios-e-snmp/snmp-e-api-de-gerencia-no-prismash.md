# SNMP e API de gerência no prismash

O agente SNMP e a API de gerência gRPC, com os certificados. Esta página faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# SNMP

O agente é **somente leitura por construção** — não existe caminho de escrita para desabilitar.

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

| Comando | O que define | Padrão |
|---------|--------------|--------|
| `snmp enabled` | roda o agente ou não | `no`   |
| `snmp listen-address` | um ou mais endereços de escuta, IPv4 e IPv6 | `127.0.0.1` |
| `snmp port` | porta UDP    | `161`  |
| `snmp enterprise-number` | o número sob o qual a MIB do Prisma é servida; `no snmp enterprise-number` volta ao do produto | `67033`, o número do Prisma na IANA |
| `snmp community` | uma comunidade SNMPv2c, somente leitura; pode haver mais de uma | nenhuma |
| `snmp trap-host` | para onde mandar as notificações: o endereço, a comunidade e, com `inform`, notificação confirmada em vez de trap; um por endereço, e digitar o mesmo endereço de novo substitui | nenhum |

Com o padrão `127.0.0.1`, o agente só responde de dentro da caixa: para o NMS alcançá-lo, `listen-address` precisa ser um endereço que ele alcança.

Para responder em IPv4 e IPv6 ao mesmo tempo, liste os dois endereços na mesma linha, separados por espaço — `snmp listen-address 192.0.2.166 2001:db8:1000:6::166`. O `api listen-address` aceita a lista do mesmo jeito. Escutar em `0.0.0.0` ou `::` não é o caminho: abriria o serviço também nas interfaces do dataplane, inclusive as públicas.

`no snmp <ajuste>` volta o ajuste ao padrão da tabela.

O agente responde **SNMPv2c e SNMPv3**, nunca v1: uma comunidade só vale em v2c, que é a versão com os contadores de 64 bits que as interfaces e a MIB do produto usam.

**Ligar o agente sem comunidade e sem usuário v3 é recusado**: seria um agente que ninguém consegue consultar. A comunidade e as senhas dos usuários v3 aparecem como `<set, not shown>` em `show configuration`.


:::info
A MIB do Prisma é servida sob o número do produto na IANA, **67033**, sem nada a configurar (desde a 0.149.13). `snmp enterprise-number <número>` a serve sob o número da sua organização; veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

:::

Para o NMS, a caixa entrega os próprios arquivos: `show snmp mib` imprime a PRISMA-ROUTING-MIB já sob o número de empresa da caixa, para carregar no NMS, e `show snmp zabbix-template` imprime um template do Zabbix 7.0 com o mesmo número, para importar - os itens, os gatilhos e um item para cada notificação que a caixa manda.

## Usuários SNMPv3

```
configure
 snmp-user <nome>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

O agente só atende um usuário v3 com autenticação **e** privacidade: configure os dois, `auth` e `priv`.

## Política de roteamento: o que a VTY confere

Prefix-lists e route-maps são escritos na sintaxe do roteamento e guardados por ele. A VTY completa os nomes que a caixa já tem:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

A completação sai da mesma fonte que o `show running-config` responde, então ela não oferece um nome que a caixa não tem.

Três coisas de uma prefix-list são da caixa, por cima da sintaxe do roteamento: uma entrada aceita `description <texto>` no fim, guardada pela caixa porque o roteamento não tem descrição por entrada; `ip prefix-list <lista> insert seq <n> before|after seq <m>` muda uma entrada de lugar, à moda do Junos; e `ip prefix-list <lista> resequence` renumera a lista de 10 em 10. As descrições acompanham as entradas nos dois casos. Para trocar o nome de uma prefix-list, de uma route-map ou de um peer group BGP em todo lugar que o cita, use `rename` no modo de configuração.


:::warning
**Uma política precisa dos daemons de roteamento de pé.** Prefix-list e route-map não pertencem a nenhum protocolo, então não é o `bgpd` que as guarda — e com o daemon dono parado o roteamento **aceita a linha e não guarda nada**, sem erro.

O `commit` recusa nesse caso e diz qual daemon falta e qual arquivo editar:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

O conselho é **diferente** do que sai para `bgpd`, e de propósito: `zebra`, `mgmtd` e `staticd` não estão em `/etc/frr/daemons`, quem os sobe é o próprio `frr`. Se um deles não está de pé, não há linha para habilitar - o que houve foi o `frr` não terminar de subir, e a resposta está no journal dele. As estáticas respondem com a mesma frase, trocando `staticd` por `mgmtd`.

Uma estrofe `router bgp` que não vai a lugar nenhum se percebe: nenhuma sessão sobe. Uma prefix-list que não vai a lugar nenhum é invisível até o tráfego que devia ser filtrado não ser.

:::

Avisos do roteamento agora chegam ao operador mesmo quando o `commit` tem sucesso:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

Antes essa linha era descartada, e a pessoa saía com uma política apontando para nada.

## O que `commit complete` passou a significar

Depois de aplicar, a caixa **lê de volta a configuração que o FRR está rodando** e compara com o que você escreveu. Se uma declaração que este commit introduziu não estiver lá, ele recusa e diz quais.

Isso existe porque a ferramenta que aplica a configuração pode terminar com sucesso tendo descartado uma linha. O sintoma é o pior que existe: você sai da janela de manutenção achando que aplicou, e o problema aparece dias depois, sem ninguém ligar uma coisa à outra.


:::info
**Nem tudo que o FRR aceita ele guarda, e isso não é erro.** Três formas, todas medidas nesta caixa e não deduzidas:

* **Ele omite.** `ip ospf hello-interval 10` é o padrão dele, então ele aceita e não grava. Mas `ip ospf dead-interval 40` também é o padrão e esse ele grava — ou seja, **não dá para prever pelo valor**, é declaração por declaração.
* **Ele reescreve.** `passive-interface vppwan0` volta como `ip ospf passive`, dentro da estrofe da interface e não da do roteador. `continue 20` volta como `on-match goto 20`. O próprio FRR avisa quando você digita a primeira.
* **Ele já tinha ligado.** `neighbor 10.0.0.2 activate` numa família ipv4-unicast é implícito, então ele aceita e não grava nada.

A caixa conhece essas formas e não reclama delas. Você não precisa mudar como escreve.

:::

Uma linha de route-map ou de prefix-list é tratada com mais rigor. Se o roteamento aceitou a sintaxe e o daemon que aplica a política recusou a linha, o `commit` diz `FRR refused <n> line(s) of your route-maps and lists`, lista as linhas e **volta ao estado anterior**. Uma cláusula que perdeu um `set` ou um `match` continua rodando, fazendo o que ninguém escreveu, por isso a caixa desfaz em vez de só avisar.

Se aparecer uma recusa aqui, a leitura é: **o que esta caixa guarda e o que o FRR está rodando não são a mesma coisa.** `show configuration` mostra a desta caixa; `start shell` e depois `vtysh -c "show running-config"` mostra a do FRR.

# API de gerência (gRPC)

A partir da versão 0.148.4 a caixa oferece uma API de gerência em gRPC (`prisma.v1`), para a interface web e outros sistemas que precisem configurar e ler a caixa sem passar pelo terminal. Ela **não é um segundo jeito de configurar**: cada chamada de configuração é a própria VTY trabalhando — o `configure`, as linhas que você digitaria, o `commit check`, o `commit`, o `commit confirmed`, o `rollback` e o `save` —, então uma recusa pela API é a mesma recusa da VTY, com as mesmas palavras, e uma mudança feita pela API aparece no `show running-config`.

Para quem vai escrever o cliente — papéis, serviços, limites, health check e o comportamento numa atualização —, veja [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs).

Ela vem **desligada**. Para ligar, você precisa de três coisas:


1. **Os certificados.** A API só aceita TLS mútuo: a caixa tem o próprio certificado e só atende quem apresentar um certificado de cliente assinado pela autoridade (CA) que você indicar. Coloque em `/etc/prisma-routing/api/` os arquivos `server.key`, `server.crt` e `clients-ca.crt` (a CA dos clientes). Com OpenSSL, numa máquina qualquer (a chave da CA, `ca.key`, fica fora da caixa):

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

Na caixa vão `server.key`, `server.crt` e o `ca.crt` com o nome `clients-ca.crt`; o cliente usa `ca.crt`, `webui.crt` e `webui.key`.


2. **A conta.** O certificado do cliente diz, no campo CN, **qual conta da caixa** ele é. A chamada tem exatamente as permissões que essa conta tem na VTY: `prisma-admin` configura tudo, `prisma-cgnat` só o CGNAT, e qualquer outra só lê; uma conta com `operator` também atualiza, reinicia e desliga a caixa e reinicia o plano de dados. Tudo o que ela muda fica registrado no histórico em nome dela. Um CN que não é conta da caixa é recusado. **O root é recusado** desde a 0.156.4, a menos que `api permit-root yes` esteja configurado: crie uma conta para o sistema, com `role administrator` se ele configura tudo, em vez de usar o root.
3. **O endereço.** A API escuta **só na rede de gerência**:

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

O que a API oferece, em resumo: abrir uma cópia da configuração (o candidato), editar com as linhas da VTY, comparar, validar, aplicar (inclusive com confirmação), confirmar, voltar uma revisão e salvar; ler interfaces, pools, assinantes, BGP, OSPF, IS-IS, VRRP e bundles; rodar qualquer `show`; e receber ao vivo os contadores das interfaces e os totais do CGNAT. Se alguém mudar a configuração enquanto o seu candidato está aberto, o commit dele é recusado mostrando a diferença, em vez de passar por cima.

Desde a 0.149.2 ela também:

* **lista a tabela de rotas** já separada em campos (VRF, prefixo, próximos saltos, protocolo, distância, métrica, se foi a escolhida), em páginas, com filtro por VRF, família, prefixo e protocolo — pensada para a tabela cheia: a primeira página chega enquanto o resto ainda está sendo lido, e a lista inteira é uma fotografia só, sem rota repetida nem faltando mesmo que a tabela mude no meio. E dá a contagem por VRF e protocolo;
* diz a **memória** da caixa em números e a **carga de cada worker** do plano de dados — pacotes por chamada e a fração do tempo gasta com pacotes, porque o CPU de um worker que faz polling fica sempre em 100%;
* diz a **velocidade do link** de cada interface, para calcular a utilização em %;
* guarda **24 horas de histórico** dos contadores, uma amostra por minuto, que sobrevive a um reinício da API (um upgrade, por exemplo): o gráfico da interface web não recomeça do zero;
* põe a **revisão** e o **comentário** no aviso de cada commit, para o cliente saber quais commits foram dele;
* responde ao **health check** padrão do gRPC, com o mesmo certificado de cliente;
* diz a quem chama **qual conta ele é e o papel dela** (administrador, operador de CGNAT ou só leitura), sem abrir um candidato.

Ela também lê **em campos o resto das telas do CGNAT**: quem estava atrás de um endereço público e uma porta, e se a resposta vale para qualquer instante (o pool determinístico, pela fórmula) ou só para agora (um bloco dinâmico ou de reserva, que já foi de outro); os assinantes mais perto de esgotar os blocos; os descartes; a memória e quantas sessões ainda cabem; os blocos de cada worker; quantas identidades a caixa tem (nunca uma identidade); a verificação da trilha de configuração; os ALGs ligados em cada pool; os encaminhamentos de porta; e se esta caixa e o par de HA mapeiam os assinantes do mesmo jeito. Num pool NAT64 o assinante vem como o prefixo IPv6 dele. Cada resposta traz junto a tela da VTY, igual ao que o terminal mostra, porque é a mesma leitura.

E lê em campos **as telas que faltavam**: o `show ospf interface` (cada interface com a área, o estado, o custo, os vizinhos, o MTU que o OSPF anuncia ao lado do MTU do dataplane, e se os dois travam a adjacência), o `show isis interface` (os circuitos, os que estão sem vizinho e se o dataplane está entregando o IS-IS ao sistema), o `show hardware` (as placas que o Linux tem, qual leva a rota padrão e o que o dataplane já pegou) e o `show logging` (a configuração de log de cada daemon de roteamento). Desde a 0.151.14 lê também o `show log` — o registro do que aconteceu na caixa, com os mesmos filtros — e o `GetSystem` diz por que o dataplane e o roteamento partiram pela última vez (`boot`, `operator`, `upgrade` ou `unexpected`), para a interface web não precisar adivinhar "reiniciou sozinho". Desde a 0.152.2 acompanha o registro ao vivo (`WatchEvents`, o `monitor log` da API), configura os destinos syslog do `system` > `logging` e lê, no `GetSystem`, se cada um está chegando. O `show snmp mib` e o template do Zabbix vêm **como arquivo**, já com o número de empresa da caixa, para importar direto no NMS.

O `ping`, o `traceroute` e o `mtr` chegam **linha a linha, enquanto rodam**, cada resposta ou salto já em campos e um resumo no fim. Valem as mesmas regras da VTY: o mesmo endereço, a mesma contagem (até 100), o mesmo limite de 300 segundos, e a caixa recusa com as mesmas palavras. Se quem chamou desistir no meio, a caixa para o teste.

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
