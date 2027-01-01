# Testar alcance: ping, traceroute e mtr

Esta página mostra como testar, de dentro da VTY, se a caixa alcança um destino. Serve para qualquer conta, inclusive uma só de leitura.


:::info
**Em poucas palavras:** `ping`, `traceroute` e `mtr` funcionam nos dois modos e em qualquer nível. Toda sonda termina sozinha: 5 pacotes por padrão, no máximo 100, e um prazo de 300 segundos.

:::

# Exemplo

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

# As três sondas

| Comando | O que faz | `count <n>` quer dizer |
|---------|-----------|----------------------|
| `ping <host>` | manda echo requests e mostra o que voltou | quantos pacotes      |
| `traceroute <host>` | o caminho até um host, uma linha por salto | teto de saltos       |
| `mtr <host>` | pinga todos os saltos do caminho e imprime um relatório | quantos ciclos       |

As três aceitam também `source <endereço>`, o endereço de origem.

**Qualquer conta pode rodá-las.** Elas não mudam nada na caixa, e quem é chamado para dizer se a caixa alcança um destino nem sempre é quem pode configurá-la. Antes, o único caminho era o `start shell`, que é só de administrador e entrega toda a capacidade de uma vez.

# Toda sonda termina sozinha

* O padrão são 5 pacotes; o máximo que `count` aceita é 100.
* Um prazo de 300 segundos interrompe a ferramenta que travar.
* Ctrl-C também volta para o prompt, sem encerrar a sessão.

Isso é de propósito: uma sonda que só para quando alguém interrompe, digitada no console serial de uma caixa no rack por quem depois foi embora, deixaria aquele console inutilizável até alguém voltar.

O `mtr` roda em **modo relatório**, não em tela cheia: uma tela curses num console serial a 115200 é ilegível.

# O que é recusado no prompt

| Você digitou | A caixa diz |
|--------------|-------------|
| `ping`       | `ping: no host`, com a forma de uso |
| `ping 1.1.1.1 count` | `not an option of this statement`: a opção veio sem valor |
| `ping x;rm`  | `not a host`: nome é letra, dígito e hífen em rótulos separados por ponto |
| `ping 1.1.1.1 count 0` | `count out of range`: é um inteiro de 1 a 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address`: a origem é um endereço, não um nome |
| `mtr ...` numa caixa sem o `mtr` | `this box has no mtr`, dizendo o pacote que o traz |

Nada do que você digita chega a um shell: a caixa monta a lista de argumentos e executa o programa direto.

# Ver também

* [Comandos do modo operacional](/s/wiki/doc/comandos-do-modo-operacional-sUOGteknQT)
* [Comandos do VTY: operacional, configuração e mudança em massa](/s/wiki/doc/comandos-do-vty-operacional-configuracao-e-mudanca-em-massa-OGgvClehwA): a visão geral
