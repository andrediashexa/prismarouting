# BFD: a queda do vizinho em milissegundos

Esta página mostra como configurar o **BFD**, que detecta em milissegundos um vizinho que parou de responder. Use em vizinhos BGP e rotas estáticas onde um enlace pode ficar de pé com o outro lado mudo.


:::info
**Em poucas palavras:** você cria um `profile` com os tempos no bloco `bfd`, e o protocolo pede a sessão: `neighbor ... bfd profile <nome>` no BGP, `bfd profile <nome>` depois do próximo salto numa estática. Com 100 ms e multiplicador 3, a queda é vista em 300 ms.

:::

# O problema

O BGP só percebe que o vizinho morreu quando o hold time acaba — 90 segundos por padrão. Uma rota estática nunca percebe: ela continua apontando para um próximo salto que parou de encaminhar.

O caso que importa é o vizinho que **para de responder com o enlace de pé** — um switch no meio que perdeu a VLAN, uma placa travada. Aí nenhuma interface cai para avisar ninguém. O BFD troca pacotes pequenos com o vizinho em intervalos de milissegundos e derruba a sessão quando eles param de chegar.

# Exemplo completo

```
configure
 bfd
  profile rapido
   receive-interval 100
   transmit-interval 100
   detect-multiplier 3
  exit
  peer 10.0.0.2 interface enp1s0
   profile rapido
  exit
 exit
 router bgp 65000
  neighbor 10.0.0.2 bfd profile rapido
 exit
 router static
  203.0.113.0/24 next-hop 10.0.0.2 bfd profile rapido
 exit
 commit
```


1. `profile rapido` cria um conjunto de tempos: 100 ms para receber e enviar, cai após 3 pacotes perdidos.
2. `peer 10.0.0.2 interface enp1s0` cria a sessão com o vizinho e usa o perfil.
3. No BGP, `neighbor 10.0.0.2 bfd profile rapido` faz o vizinho BGP cair junto com o BFD.
4. Na estática, `bfd profile rapido` faz a rota sair da tabela quando o BFD cai.

**O que foi medido.** Com 100 ms e multiplicador 3, a sessão cai depois de 300 ms sem pacote. No laboratório, com o vizinho mudo e o enlace de pé: o BFD viu a queda em 252 ms, a rota estática saiu da tabela de encaminhamento em 252 ms e a rota aprendida por BGP em 325 ms — com o hold time do BGP em 30 segundos. Sem o BFD, nenhuma das duas saiu em 12 segundos.

# Os comandos

Dentro de `bfd`:

| Comando | O que faz |
|---------|-----------|
| `peer <endereço> [multihop] [local-address <endereço>] [interface <interface>] [vrf <nome>]` | uma sessão com um vizinho; entra no bloco dela |
| `profile <nome>` | um conjunto de tempos com nome, que sessões e protocolos usam; entra no bloco dele |
| `exit`  | sai do bloco |

Dentro de um `peer` ou de um `profile`:

| Comando | O que faz |
|---------|-----------|
| `detect-multiplier <2-255>` | quantos pacotes perdidos até a sessão cair (padrão 3) |
| `receive-interval <10-4294967>` | o intervalo mais lento em que esta caixa quer receber, em ms (padrão 300) |
| `transmit-interval <10-4294967>` | o intervalo mais rápido em que esta caixa envia, em ms (padrão 300) |
| `echo-mode` | manda pacotes de eco que o vizinho devolve; só IPv4, a não ser que o vizinho também seja FRR |
| `echo receive-interval` e `echo transmit-interval` | os intervalos do eco, em ms (padrão 50) |
| `passive-mode` | espera o vizinho falar primeiro |
| `minimum-ttl <1-254>` | só multihop: o menor TTL aceito (padrão 254) |
| `shutdown` | segura a sessão derrubada, mantendo a configuração |
| `profile <nome>` | só dentro de um `peer`: a sessão usa os tempos daquele perfil; o que for configurado na própria sessão vale por cima |

O mesmo `profile <nome>` quer dizer duas coisas: no nível do `bfd` ele **cria** o perfil; dentro de um `peer` ele **usa** o perfil. O prompt mostra onde você está.

# Quem pede a sessão

Quem pede a sessão é o protocolo:

* no BGP, `neighbor <endereço> bfd [profile <nome>]` ([Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ));
* numa rota estática, `bfd` depois do próximo salto;
* no OSPF, no OSPFv3 e no IS-IS, na interface, com ou sem perfil: `ip ospf bfd`, `ip ospf bfd profile <nome>` (e `ipv6 ospf6 bfd ...`, `isis bfd ...`). A caixa escreve a linha `bfd` sozinha antes da do perfil, porque o FRR recusa o perfil sem ela.

Um `peer` no bloco `bfd` serve para dar à sessão tempos próprios, e para ela existir mesmo sem nenhum protocolo pedindo.

# API e SNMP

* As sessões saem pela API, campo a campo e com um aviso a cada mudança de estado.
* Saem também pelo SNMP, na BFD-STD-MIB (RFC 7331), que o agente da própria caixa responde. Uma sessão que cai ou volta gera os avisos `bfdSessDown` e `bfdSessUp` da própria MIB (desde a 0.152.3), para cada `snmp trap-host` configurado; veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).
* A configuração do BFD também é lida e escrita campo a campo pela API: as sessões e os perfis do bloco `bfd`, o perfil de BFD de um vizinho BGP e o BFD de uma rota estática. Uma sessão é identificada pelo endereço, pelo multihop, pelo endereço local, pela interface e pela VRF, como o FRR a identifica. Remover uma sessão, um perfil ou o bloco inteiro remove tudo o que está dentro deles.


:::warning
**Numa caixa atualizada por uma versão de correção, o BFD só funciona depois do reboot.** Quem roda as sessões é o `bfdd`, e ele é ligado pelo contêiner de roteamento quando esse contêiner sobe na versão nova — o que, numa atualização de correção, acontece no próximo reboot. Até lá o `commit` recusa qualquer configuração com `bfd`, dizendo que o `bfdd` não está rodando e que o reboot o liga. É de propósito: sem o `bfdd`, o BGP e a rota estática aceitam a palavra `bfd` e nenhuma sessão é criada — o vizinho ficaria vigiado por ninguém.

:::

# Como saber se deu certo

* `show bfd peers` — duas linhas por sessão: onde ela roda (salto único ou multihop, a interface, a origem, o perfil, e se foi pedida por um protocolo), e depois o estado, há quanto tempo, o intervalo, em quanto tempo ela cai, o diagnóstico quando há um e quantas vezes caiu.
* `show bfd peer <endereço>` — cada sessão com aquele vizinho em detalhe: os tempos desta caixa e os do vizinho, o tempo de detecção, o eco, os pacotes que entraram e saíram, e quantas vezes subiu e caiu.

# Próximo passo

* [Ver a tabela de rotas e os daemons](/s/wiki/doc/ver-a-tabela-de-rotas-e-os-daemons-sHCGHdFNG0)
