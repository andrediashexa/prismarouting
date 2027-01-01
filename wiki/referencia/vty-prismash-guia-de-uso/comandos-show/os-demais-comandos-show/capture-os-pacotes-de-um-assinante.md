# capture: os pacotes de um assinante

Esta página mostra como capturar os pacotes de um assinante por alguns segundos ou minutos e ler o resumo. Use para ver o que o tráfego do cliente realmente faz, por exemplo se a porta de um jogo é uma que o CGNAT consegue manter.


:::info
**Em poucas palavras:** `capture <endereço-interno>` guarda os cabeçalhos dos pacotes de um assinante, dos dois lados do CGNAT, e no fim imprime uma linha por porta com uma **leitura** (`both-ways`, `inbound-first`, `receive-only` ou `send-only`). Só administradores podem usar, e só uma captura por vez.

:::

# A sintaxe

```
capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <caminho>]
```

| Opção | O que faz |
|-------|-----------|
| `<A.B.C.D>` | O endereço **interno** do assinante: um host, nunca uma rede |
| `packets <n>` | Para nesse número de pacotes (200.000 no máximo) |
| `seconds <n>` | Para depois desses segundos (120 no máximo) |
| `port <n>` | Só essa porta |
| `proto udp\|tcp\|icmp` | Só esse protocolo |
| `snaplen <n>` | Quantos bytes guardar de cada pacote (até 256; sem ele, 96) |
| `file <caminho>` | Grava o pcap, para `tcpdump -r` ou Wireshark (modo 600) |

Também está na API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`), para o prisma-web.

# Exemplo

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

# Como ler

O bloco de cima mostra a captura rodando e depois terminada: o assinante, quantos pacotes foram guardados (e quantos se perderam com o anel cheio), quantos bytes de cada um, e quem pediu.

A tabela de baixo tem uma linha por porta:

| Coluna | O que significa |
|--------|-----------------|
| `port` | O protocolo e a porta do assinante |
| `out`, `in` | Pacotes de saída e de entrada |
| `remotes` | Quantos remotos |
| `remote ports` | As portas deles |
| `reading` | A leitura da porta (abaixo) |

| Leitura | Quer dizer |
|---------|------------|
| `both-ways` | O assinante envia da porta e recebe nela |
| `inbound-first` | O remoto chegou à porta antes de o cliente enviar por ela |
| `receive-only`, `send-only` | Só num sentido |

**Os dois lados do CGNAT.** Cada pacote é guardado dos **dois** lados: o upload antes de o CGNAT trocar o endereço, o download depois. Assim o que você lê é o que a própria máquina do cliente vê.

A captura termina no número de pacotes, nos segundos ou com Ctrl-C.

# O que ela não faz, de propósito

* Guarda **os cabeçalhos e os primeiros 96 bytes** de cada pacote (até 256 com `snaplen`), nunca o resto do conteúdo.
* É só para **administradores**. Cada início, parada e remoção fica no log da caixa, com quem pediu.
* **Uma captura por vez.**
* É recusada, ou parada, se o worker mais ocupado passar de 70%.
* O plano de dados a encerra no prazo mesmo que o plano de controle tenha morrido.
* Captura só IPv4 (o IPv6 é encaminhado, não traduzido).
* Pedir por endereço público e porta, ou pelo nome do cliente, não está nela.

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
