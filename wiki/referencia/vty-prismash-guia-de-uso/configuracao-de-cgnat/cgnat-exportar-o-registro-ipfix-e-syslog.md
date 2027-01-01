# CGNAT: exportar o registro (IPFIX e syslog)

Esta página mostra como mandar os eventos de bloco do CGNAT para um coletor. É esse registro que responde, meses depois, a pergunta "quem usava esta porta pública naquele instante?".


:::info
**Em poucas palavras:** você diz para onde mandar (`logging udp`, `logging tcp` ou `logging syslog`) e liga. Prefira TCP: se o coletor cair, a caixa guarda o que ele não recebeu e reenvia quando ele volta.

:::

# Os termos

* **Coletor** é o servidor que recebe e guarda os registros.
* **IPFIX** é um formato padrão para exportar registros de rede. A caixa manda um registro por bloco de portas entregue ou devolvido.
* **Syslog** é o formato de log de texto que quase todo coletor entende. Aqui ele sai na RFC 5424, por TCP.

# Exemplo completo

```
prisma# [edit nat / cgnat] logging udp <coletor> src <origem>
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```


1. `logging udp <coletor> src <origem>` diz para onde vai a exportação IPFIX por UDP e de qual endereço ela sai.
2. `logging enable` liga a exportação por UDP.
3. `commit` aplica.

# Os comandos

Todos ficam dentro de `nat` > `cgnat`.

## IPFIX por UDP

| Comando | O que faz |
|---------|-----------|
| `logging udp <coletor> src <origem> [port <n>]` | para onde vai a exportação IPFIX por UDP |
| `logging enable` | habilita a exportação por UDP |
| `logging disable` | desabilita a exportação por UDP |
| `logging udp disable` | apaga o destino UDP |

## IPFIX por TCP

| Comando | O que faz |
|---------|-----------|
| `logging tcp <coletor> [port <n>]` | exporta IPFIX por TCP |
| `logging tcp disable` | para a exportação por TCP |

## Syslog

| Comando | O que faz |
|---------|-----------|
| `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta os mesmos eventos como linhas syslog RFC 5424, por TCP |
| `logging syslog disable` | para a exportação syslog |

## Regras

* `src` não é opcional.
* O destino tem que existir antes de `enable`. Sem ele, `commit check` recusa e nada é aplicado.
* Sem `port`, o IPFIX vai para a 4739 e o syslog para a 601.
* UDP, TCP e syslog são independentes: dá para exportar por mais de um ao mesmo tempo.

# Por que existe o TCP

A pergunta que importa não é "o coletor recebeu?". É **"o que acontece quando o coletor cai?"**.

* Com UDP, a resposta é silêncio: o que foi mandado enquanto ele estava fora se perde.
* Por TCP — IPFIX ou syslog — o que o coletor não recebeu fica guardado na caixa e é reenviado, em ordem, quando ele volta.

# Por que existe o syslog, e o `enterprise`

O syslog existe para o coletor que não fala IPFIX, que é a maioria.

O `enterprise` é obrigatório. Ele é o **seu** número de empresa privada na IANA. A RFC 5424 reserva os nomes sem esse sufixo para o que a própria IANA registrou, e toda linha que a caixa escreve o carrega. Sem ele, o `commit` recusa a linha.


:::warning
**O** `**commit**` **não avisa quando falta exportação.** Um pool BPA, ou determinístico com `reserve`, numa caixa que não exporta nada, **não** recebe aviso no `commit`. Quem diz se a caixa exporta é o `show cgnat logging` (e o `prisma-routing-selftest`). Confira ali, porque sem o registro não há como dizer quem usava uma porta.

:::

# Como saber se deu certo

Rode `show cgnat logging` e confira que a caixa está exportando para o coletor que você configurou.

# Próximo passo

* [CGNAT: quem estava no endereço (identity)](/s/wiki/doc/cgnat-quem-estava-no-endereco-identity-h2Q5KvmwEg)
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — a visão geral
