# Protocolos e ALGs

Esta página diz quais protocolos atravessam este CGNAT sozinhos, quais precisam de ALG e quais **não são suportados**. É para quem está diagnosticando "funciona na LAN, mas não pela internet".


:::info
**Em poucas palavras:** cinco ALGs vêm prontos e **ligados** em todo pool IPv4: `ftp`, `rtsp`, `pptp`, `esp` e `sip` (só SIP sobre UDP). Você só mexe neles para desligar um que atrapalha. Na dúvida, o ALG deixa o pacote intocado em vez de reescrever errado.

:::

# Por que alguns protocolos precisam de ajuda

Alguns protocolos carregam endereço ou porta **dentro do payload** (o conteúdo do pacote). Eles quebram atrás de qualquer NAT, a menos que o NAT reescreva o payload também. O canal de controle sobe, anuncia um endereço privado para o outro lado, e a conexão de dados nunca se estabelece.

O **ALG** (*Application-Level Gateway*) é a parte da caixa que entende esses protocolos e reescreve esse anúncio. Pense num tradutor que corrige o endereço do remetente escrito dentro da carta, não só no envelope.

# O que está construído

São cinco, ligáveis e desligáveis por pool com `alg <nome> <on|off>`. Todos vêm **ligados**: um pool que não diz nada sobre ALG tem os cinco funcionando.

| ALG | O que reescreve | Sintoma sem ele |
|-----|-----------------|-----------------|
| `ftp` | `PORT`/`EPRT` e as respostas 227/229 | FTP funciona em modo passivo e falha em ativo, ainda comum em equipamento industrial e legado |
| `rtsp` | o `client_port` do cabeçalho Transport | câmera IP e alguns streamers: funciona na LAN, quadro preto de fora |
| `pptp` | o canal de controle e o canal de dados GRE | VPN para concentrador corporativo antigo não conecta de jeito nenhum |
| `esp` | nada do payload: só amarra o túnel ao gateway remoto | vários assinantes atrás de um endereço público não conseguem IPsec sem NAT-T |
| `sip` | `Via`, `Contact` e o SDP (`c=` e `m=`) do SIP **sobre UDP**, e abre o par RTP/RTCP | VoIP registra, mas ninguém consegue ligar para o assinante, ou a chamada completa sem áudio |

## Desligar ou religar um ALG

O comando serve para o caso contrário: desligar um que atrapalha, ou religar o que alguém desligou.


1. Desligue (ou ligue, com `on`) no pool:

   ```
   configure
    nat
     cgnat
      pool residencial
       alg sip off
       exit
      exit
     exit
    commit
   ```
2. Para apagar a escolha e voltar ao padrão (ligado), use `no alg sip` no mesmo lugar.

É ajuste **aplicado no lugar**: não derruba sessão.

## Ver o que está valendo

Para ver o que o **dataplane** (a parte da caixa que encaminha os pacotes) está de fato aplicando, e não o que o arquivo diz, pool a pool, com os cinco e o estado de cada um:

```
show cgnat alg
```

# O que NÃO está construído

| Protocolo | Sintoma | Situação |
|-----------|---------|----------|
| **SIP sobre TCP/TLS** | pouco comum em CPE residencial; TLS é intocável por qualquer NAT | ausente, por decisão |
| **TFTP**  | provisionamento de alguns CPE | ausente, por decisão: não será construído |
| **GRE puro** (sem PPTP) | túnel GRE simples, sem canal de controle | não é traduzido: não tem identificador por fluxo, e vários assinantes atrás de um endereço não seriam separáveis. É descartado com contador próprio |

Deliberadamente **não** serão construídos: H.323, MGCP, SCCP, MSRPC, NetBIOS, IRC/DCC, TFTP e DNS.

# A regra que protege o tráfego

Um payload malformado ou inesperado **deixa o pacote intocado** e incrementa um contador. Nunca é reescrito na dúvida.

O motivo: um ALG que reescreve um payload que interpretou errado é pior do que ALG nenhum, porque corrompe tráfego que apenas deixaria de conectar.

Por isso, para verificar um ALG, olhe o **pacote capturado**, e não o contador. Um ALG incrementa o contador dele tendo a reescrita saído certa ou não.

## Os contadores dos ALGs

Os contadores de cada ALG aparecem em `show cgnat drops`, na parte que lista tudo o mais que o CGNAT contou, só os que não estão em zero: `SIP messages rewritten` ao lado de `SIP message not understood, left untouched`, e o mesmo par para FTP, RTSP e PPTP.

* Um contador de "reescrito" subindo diz que o ALG está vendo o protocolo.
* Um de "não entendido" subindo diz que existe um equipamento cujo formato ele se recusa a tocar.

# Diagnóstico: aplicação não funciona atrás do CGNAT

| O que você vê | Causa provável | O que fazer |
|---------------|----------------|-------------|
| Protocolo carrega endereço no payload: FTP, RTSP, PPTP, SIP/UDP, ESP | ALG desligado ou formato que o ALG recusa | confira o ALG no pool com `show cgnat alg` e os contadores em `show cgnat drops` |
| Protocolo é SIP/TCP, TFTP ou GRE puro | não há ALG para ele neste produto | veja a tabela "O que NÃO está construído" acima |
| Conecta e trava no meio | MSS / PMTUD    | use `tcp-mss auto` no pool; dentro de túnel, veja [PPTP, IPsec e o túnel que trava](/s/wiki/doc/pptp-ipsec-e-o-tunel-que-trava-no-primeiro-arquivo-hGoLPphDeI) |
| Nenhum dos casos acima | filtragem ou sessão | `show cgnat drops` e [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) |

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [PPTP, IPsec e o túnel que trava no primeiro arquivo](/s/wiki/doc/pptp-ipsec-e-o-tunel-que-trava-no-primeiro-arquivo-hGoLPphDeI) | Limites do PPTP e do IPsec, e o PMTUD dentro de túneis |
| [O ALG de SIP em detalhe](/s/wiki/doc/o-alg-de-sip-em-detalhe-3YFg2tHIId) | O que o ALG de SIP reescreve, o que ele não toca e por que não trata SIP sobre TCP |
| [FTP num pool NAT64](/s/wiki/doc/ftp-num-pool-nat64-YMtO01yMLP) | O ALG da RFC 6384, desligado por padrão |

# Ver também

* [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) — quando o problema é filtragem, não payload
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos `alg` e `tcp-mss`
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — como ligar um ALG passo a passo
