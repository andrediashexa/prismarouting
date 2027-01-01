# Log de eventos: o que entra no registro

Esta página explica o que o registro de eventos da caixa guarda, quanto cabe nele e como ler cada linha.

# Quem escreve e quanto cabe

O registro é escrito por quem age (a VTY, a API, os scripts do host) e por um **vigia** no host. O vigia lê o estado da caixa a cada poucos segundos e registra o que mudou desde a leitura anterior.

* Nada é copiado do journal nem dos logs do FRR. A rotina que enche o journal não aparece aqui.
* O registro fica no volume de registros da caixa e sobrevive a reboot e a atualização.
* O tamanho é limitado: dois arquivos de 256 KiB, cerca de 3000 eventos. Quando enche, o mais antigo sai.

Cada evento tem a hora, um **nível**, uma **origem**, um **tipo** e uma frase. Quando se sabe, ele diz também quem fez e de onde.

# Nível: quão grave é

| Nível | Quando |
|-------|--------|
| `error` | um alarme de módulo, a caixa desistindo do dataplane |
| `warning` | algo que pede atenção: enlace caído, sessão BGP saindo de Established, partida que ninguém pediu, login com senha errada |
| `notice` | uma mudança normal: commit, enlace de volta, sessão de pé, login |
| `info` | rotina: logout, a cabeça da trilha de sessões PPPoE |

# Origem: quem viu

| Origem (`source`) | Quem viu |
|-----------------|----------|
| `vty`           | uma sessão da VTY |
| `api`           | a API de gerência |
| `host`          | o host: o boot, logins, as placas que o Linux tem, a caixa desistindo do dataplane, o plano de controle PPPoE |
| `dataplane`     | as portas do dataplane, os módulos delas, os pools, a exportação de log do CGNAT |
| `routing`       | o FRR: sessões BGP e BFD |

O **dataplane** é a parte da caixa que encaminha os pacotes. O **FRR** é o software de roteamento (BGP, OSPF, BFD).

# Tipo: o que aconteceu

| Tipo (`kind`) | O que é |
|-------------|---------|
| `commit`, `rollback`, `confirm`, `confirm-expired` | a configuração mudou, voltou, foi confirmada, ou um `commit confirmed` venceu e foi desfeito |
| `asked`     | um reinício, atualização, reboot ou desligamento pedido, e por quem |
| `start`, `boot`, `upgraded` | o dataplane, o roteamento ou o plano de controle PPPoE partiu, **com a causa**; a caixa subiu; uma atualização terminou |
| `settings`  | as configurações de SNMP, da API ou de `system` > `logging` aplicadas ou recusadas por um commit |
| `link`      | enlace de uma porta caiu ou voltou, administrativo ou não; ou caiu e voltou entre duas leituras, com quantas vezes |
| `transceiver` | módulo inserido, removido, trocado; RX ou temperatura além de um aviso ou alarme, e de volta |
| `bgp`, `bfd` | sessão de pé, ou caída com o motivo do FRR ou o diagnóstico do bfdd |
| `pool`      | pool CGNAT sem bloco livre, e com bloco livre de novo |
| `collector` | a exportação dos registros do CGNAT perdeu ou alcançou o coletor dela |
| `login`     | login, logout, login com senha errada |
| `gave-up`   | a caixa desistiu do dataplane, ou um `system dataplane restart` não terminou |
| `exit`, `radius`, `trail` | com PPPoE: o plano de controle parou, um servidor RADIUS caiu ou voltou, a cabeça da trilha de sessões |

# Duas regras contra o ruído


1. **Coisa que fica caindo e voltando** sai quatro vezes em 5 minutos. Dali em diante, sai uma linha por janela de 5 minutos, com a contagem.
2. **O que já estava errado quando o vigia começou** (uma porta ligada sem enlace, um módulo além do aviso, uma sessão configurada que não subiu) é dito uma vez por boot, no presente, começando por `standing at start:`.

# Próximo passo

[Log de eventos: ler na própria caixa](/s/wiki/doc/log-de-eventos-ler-na-propria-caixa-ERkSwFe0Uu)
