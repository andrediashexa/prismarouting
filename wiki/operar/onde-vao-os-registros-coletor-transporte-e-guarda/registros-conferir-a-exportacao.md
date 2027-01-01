# Registros: conferir a exportação

Esta página mostra como saber, na caixa, se os registros estão chegando ao coletor, e o teste que prova que a guarda aguenta uma queda.

# O comando

```
show cgnat logging
```

A tela tem uma parte para o UDP e uma para cada transporte TCP.

| Linha | O que responde |
|-------|----------------|
| `state` | se a exportação por UDP está ligada |
| `exporter` | para onde vai o UDP. `none: nothing is sent over UDP` quer dizer que nada sai por UDP, **mesmo com** `**state enabled**` |
| `sender` | quem envia o UDP: o contêiner de log, ou o dataplane e por quê |
| `exhaustion` | quantas repetições de portas esgotadas não viraram registro: vai um por assinante a cada 10 segundos |
| `queue`, `export` | eventos descartados com uma fila cheia, a de um núcleo do dataplane ou a do contêiner de log |
| `boot marker` | o template do marcador, quantos foram enviados e o instante de início desta encarnação do dataplane |
| `TCP streams carried by` | quem carrega os dois transportes TCP: `the log container` ou `the dataplane` |
| `TCP transport` e `syslog transport` | cada uma com o coletor e o estado da conexão: `connected`, `connecting` ou `disconnected`; um transporte desligado aparece como `disabled` |
| `enterprise` | no syslog: o número de empresa, a facility e a severity em uso |
| `spill` | por transporte: bytes que foram para o disco, quantos já voltaram ao coletor e quantos foram descartados, desde o início |
| `file` | por transporte: os bytes no arquivo de transbordo agora, o teto dele e quanto o teto já recusou |
| `ceiling` | por transporte: de onde veio o teto (o volume de log, o que fica reservado e quantos transportes o dividem, ou os 256 MB fixos quando o transbordo não está num volume próprio) e, na linha de baixo, quantos dias de coletor fora do ar ele aguenta a 200 mil assinantes |

# O que procurar

| O que você vê | O que quer dizer | O que fazer |
|---------------|------------------|-------------|
| `disconnected` por mais que alguns segundos | o coletor está fora do ar ou inalcançável pelas rotas do Linux. Os bytes em disco na linha `spill` sobem enquanto isso durar | trazer o coletor de volta ou corrigir a rota até ele |
| descartados na linha `spill` acima de zero | houve registro perdido | conferir o espaço do volume de log e o coletor |
| a linha `file` chegando ao teto | o coletor está fora há tempo demais, e o que vier depois do teto vai ser perdido | trazer o coletor de volta antes do teto |
| bytes em disco e reenviados iguais, com a conexão `connected` | o coletor voltou e recebeu tudo o que ficou para trás | nada        |

# Outros avisos

* **UDP:** o autoteste de boot compara o que a configuração pede com o que o dataplane tem, e falha quando os dois não batem.
* **Pool sem exportação:** o `commit check` avisa, nomeando o pool, quando um pool BPA (ou determinístico com `reserve`) fica numa caixa em que nada exporta.
* **Coletor que some e volta:** a própria caixa registra, em `show log kind collector`. Esse registro vai para os coletores de syslog de `system` > `logging`. Pelo SNMP, os avisos `recordsTransportChange` e `recordsLost` dizem o mesmo à NMS.

# Como saber se deu certo

Antes de dar a guarda por montada, faça o teste que importa:


1. Com tráfego de assinante passando, derrube o coletor por alguns minutos.
2. Traga o coletor de volta.
3. Confira no **coletor** que as alocações e liberações do intervalo chegaram.


:::success
As alocações e liberações do intervalo estão no coletor, e `show cgnat logging` mostra a conexão `connected`, com bytes em disco e reenviados iguais: a guarda aguenta uma queda do coletor.

:::

# Ver também

* [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC)
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq)
