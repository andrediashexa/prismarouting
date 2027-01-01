# Diagnóstico: que comando responde a cada pergunta

Esta página põe a pergunta que chega no chamado ao lado do comando que a responde. As perguntas estão agrupadas por assunto.

# Assinantes e CGNAT

| Pergunta | Comando |
|----------|---------|
| "esse assinante não navega" | `show cgnat subscriber <ip-interno>` |
| "está caindo pacote" | `show cgnat drops` |
| "de quem era esse IP:porta?" | `show cgnat translation <ip> <porta>` |
| "o pool vai encher?" | `show cgnat top` |
| "quantas sessões, por thread?" | `show cgnat session` |
| "cabe mais sessão na memória do CGNAT?" | `show cgnat memory` |
| "quais ALGs estão valendo?" | `show cgnat alg` |
| "o coletor está recebendo?" | `show cgnat logging`, e `show log kind collector` para quando ele sumiu e voltou |

# Configuração e auditoria

| Pergunta | Comando |
|----------|---------|
| "quem mudou o pool, e quando?" | `show cgnat history` |
| "a trilha de configuração foi adulterada?" | `show cgnat history verify` |
| "o que estou prestes a aplicar?" | `show configuration compare` |
| "o que da configuração salva ficou esperando uma placa?" | `show configuration pending` |
| "quem fez commit, e de onde?" | `show log source vty` (ou `source api`) |

# O registro de eventos da caixa

| Pergunta | Comando |
|----------|---------|
| "o que aconteceu na caixa?" | `show log` |
| "por que o dataplane reiniciou?" | `show log source dataplane`, e a linha `started by:` de `show system uptime` |
| "essa porta caiu? quando, e quantas vezes?" | `show log kind link` |
| "por que a sessão BGP caiu?" | `show log kind bgp` (o motivo do FRR) e `show log kind bfd` |
| "quem entrou na caixa, e quem errou a senha?" | `show log kind login` |
| "o pool esgotou?" | `show log kind pool` |
| "o que já estava errado quando a caixa subiu?" | `show log`: as linhas `standing at start:` da primeira leitura do boot |
| "quero ver os eventos chegando" | `monitor log` (os mesmos filtros; Ctrl-C para) |
| "os eventos estão chegando no meu syslog?" | `show system logging`; veja [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) |

# Interfaces e enlaces

| Pergunta | Comando |
|----------|---------|
| "a porta caiu ou alguém deu shutdown?" | `show interface terse` |
| "para que serve essa porta?" | `show interface description` |
| "o enlace está cheio?" | `show interface utilization <nome>` |
| "quanta luz chega nessa porta? o módulo está bem?" | `show interface <nome> transceiver` |
| "o agregado LACP está inteiro?" | `show lacp` |
| "a caixa alcança esse destino?" | `ping`, `traceroute` ou `mtr` |

# Sistema e hardware

| Pergunta | Comando |
|----------|---------|
| "que versão é essa máquina?" | `show version` |
| "quais daemons de roteamento estão de pé?" | `show version` |
| "quais placas a caixa tem, e qual ela tomou?" | `show hardware` |
| "quais núcleos fazem o quê?" | `show system cpu` |
| "quanto cada núcleo está ocupado? tem steal?" | `show system cpu cores` |
| "como a memória está dividida?" | `show system memory` |
| "o ajuste da caixa está bom? o que mudar?" | `show system tuning` e `show system tuning advice` |

# Ver também

* [Diagnóstico: sintomas conhecidos](/s/wiki/doc/diagnostico-sintomas-conhecidos-FDAuq5SfhV)
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4)
