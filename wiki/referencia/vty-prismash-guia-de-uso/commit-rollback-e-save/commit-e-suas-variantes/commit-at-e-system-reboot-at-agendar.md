# commit at e system reboot at: agendar

Esta página mostra como deixar a caixa aplicar uma mudança ou reiniciar num horário marcado, por exemplo às 03:00, sem ninguém acordado.


:::info
**Em poucas palavras:** `commit at 03:00` valida agora e aplica às 03:00. Quem cumpre é a **caixa**: sair da VTY não cancela. Se alguém mexer na configuração antes do horário, a caixa recusa aplicar a candidata antiga.

:::

# Exemplo

```
prisma# [edit] commit at 03:00
prisma# [edit] show schedule
```


1. `commit at 03:00` valida a candidata agora e a aplica às 03:00 — hoje, se ainda não passou; senão, amanhã.
2. `show schedule` mostra o que está agendado, quando, e por quem.

# Os comandos

| Digitado | O que a caixa faz |
|----------|-------------------|
| `commit at 03:00` | valida a candidata agora e a aplica às 03:00 — hoje, se ainda não passou, senão amanhã |
| `commit at tomorrow 03:00` | o mesmo, no dia seguinte (também `today`, um dia da semana em inglês ou `2026-12-20 03:00`) |
| `system reboot at 04:30` | reinicia a caixa nesse momento; as sessões terminam e ela volta sozinha |
| `show schedule` | o que está agendado, quando, e por quem |
| `clear schedule [commit \| reboot]` | cancela o agendamento, ou os dois |

# Como funciona

Quem agenda uma mudança para as 03:00 está dormindo às 03:00, e a sessão que digitou o comando já acabou. Por isso quem cumpre é a **caixa**, não a sessão: o agendamento é um arquivo, e uma unidade do sistema o consulta a cada 15 segundos. Sair do VTY não cancela nada.

* O horário é o do relógio da caixa.
* Aceita-se de 1 minuto a 30 dias à frente. Depois disso a caixa recusa, para que um agendamento esquecido não fique para sempre.
* Há um `commit at` e um `system reboot at` por vez. Agendar de novo troca o anterior.
* Todo agendamento, cumprimento, recusa e cancelamento vai para o histórico de eventos.

# Quando o agendamento não se cumpre

**Um** `**commit at**` **só se cumpre numa caixa que não mudou.** Ele guarda a configuração em vigor contra a qual a candidata foi escrita. No momento marcado, se a configuração em vigor já é outra, alguém mexeu na caixa no intervalo, e aplicar a candidata antiga desfaria o trabalho dessa pessoa. A caixa **recusa**, registra o motivo no histórico de eventos e apaga o agendamento.

**Uma caixa desligada no momento marcado não "tira o atraso".** Passados 10 minutos do horário, a ação é descartada e o evento diz isso. Um reinício marcado para as 03:00 que encontra a caixa subindo às 09:00 é o reinício que ela acabou de fazer.

# Como saber se deu certo

Antes do horário, `show schedule` mostra o agendamento. Depois, o histórico de eventos registra se ele foi cumprido, recusado ou descartado.

# Ver também

* [commit e suas variantes](/s/wiki/doc/commit-e-suas-variantes-U227wMdBkM) — a página que reúne este assunto
