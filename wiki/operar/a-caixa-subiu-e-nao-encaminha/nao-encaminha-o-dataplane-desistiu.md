# Não encaminha: o dataplane desistiu

Quando o dataplane não consegue subir, a caixa desiste dele, devolve as placas ao Linux e grava o motivo num arquivo. Esta página explica esse mecanismo e como ler o motivo **antes** de reiniciar.


:::warning
**Leia o arquivo do motivo antes de reiniciar.** O reinício apaga o log do container do dataplane. O arquivo fica em `/var/log` justamente para sobreviver a ele.

:::

# O que acontece

O dataplane roda num **container** (um ambiente isolado dentro do Linux da caixa). Se ele não consegue subir, o container é reiniciado algumas vezes e então para de tentar. Nesse ponto, a placa já tinha sido tirada do Linux para ser entregue ao dataplane, e a caixa ficaria sem interface nenhuma.

**Um vigia de placa cuida disso.** A cada 5 segundos, a partir de dois minutos depois do boot, ele verifica se o container do dataplane parou de vez. Se parou, ele:


1. grava o motivo em `/var/log/prisma-routing/why-the-dataplane-stopped`: o estado do container, o código de saída e as últimas 80 linhas que o dataplane escreveu;
2. devolve **todas** as placas tomadas ao driver do kernel;
3. sobe as interfaces do Linux de novo, para a caixa voltar a ser alcançável.

Ele devolve as placas uma vez por boot. Antes de chegar a isso, ele cuida de dois casos:

* um dataplane que caiu e que o Docker subiu de novo recebe do vigia a configuração em vigor, alguns segundos depois;
* um dataplane que saiu sozinho com status 0, sem ninguém mandar, é iniciado de novo, até cinco vezes por boot.

Na prática, uma caixa cujo dataplane não sobe volta a ter a placa no Linux uns dois minutos depois do boot, sem dataplane.

# Ler o motivo


1. Com o dataplane parado, `show version` aponta para o arquivo:

   ```
   show version
   ```

   A linha do plugin diz que o dataplane não está respondendo e termina com `the dataplane gave up and /var/log/prisma-routing/why-the-dataplane-stopped has what it printed before it did`.
2. Uma conta de administrador abre um shell com `start shell` e lê o arquivo:

   ```
   start shell
   cat /var/log/prisma-routing/why-the-dataplane-stopped
   exit
   ```
3. Olhe as últimas linhas: são as que dizem o motivo. As mais comuns estão na próxima página.

# Próximo passo

[Não encaminha: as causas e o conserto](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam)
