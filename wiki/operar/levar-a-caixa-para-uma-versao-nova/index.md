# Levar a caixa para uma versão nova

Esta página mostra como colocar uma versão nova do Prisma Routing numa caixa que já está em produção. Existem dois caminhos, e eles custam coisas muito diferentes: aqui você vê qual é o seu, o que cada um custa e em que ordem fazer.


:::info
**Em poucas palavras:** o caminho normal é o **pacote de atualização** (`system upgrade <versão>`): troca os arquivos do produto, não mexe no disco e só pede um reinício do dataplane, na hora que você escolher. A **reinstalação pela mídia** apaga o disco inteiro e só é usada quando o pacote recusa ou a máquina é nova. Nos dois casos: `save` antes de reiniciar.

:::

# Qual dos dois é o seu

|     | O pacote de atualização | A reinstalação pela mídia |
|-----|-------------------------|---------------------------|
| Quando | Sempre que o pacote aceitar a caixa | Quando o pacote recusa, ou quando a máquina é nova |
| O disco | Intocado                | **Apagado**               |
| Configuração, contas, comunidades SNMP | Ficam                   | Somem                     |
| Trilha de configuração e transbordo do exportador | Ficam                   | Somem                     |
| Parada | Só o reinício do dataplane, e no horário que você escolher | A janela inteira, com boot pela mídia |
| Publicado para | Toda versão, a partir da 0.79.0 | Só as versões completas (as que mudam o primeiro ou o segundo número) |
| Tamanho do download | Perto de 200 MB, com as imagens dos contêineres | Centenas de megabytes     |

**O pacote é o caminho normal.** A reinstalação existe para a máquina nova e para o caso em que a versão nova muda a plataforma por baixo do produto. Você não precisa adivinhar: o pacote confere isso sozinho e **recusa antes de escrever qualquer coisa**, dizendo o que a caixa tem e o que a versão nova precisa.


:::warning
**Rode** `**save**` **depois de atualizar e antes de reiniciar.** Duas mudanças de forma fazem uma caixa atualizada recusar o próprio arquivo salvo no boot e subir **sem configuração nenhuma**:

* a partir da 0.125.2, o CGNAT fica nos níveis `nat` > `cgnat`, e a forma de uma linha (`nat cgnat pool ...`, `nat cgnat interface ...`) não é mais aceita. **Isso vale para toda caixa que tem CGNAT configurado**;
* a partir da 0.122.10, a forma `route <prefixo> <próximo-salto>` dentro de `router static` não é mais aceita.

A configuração continua valendo depois do pacote, porque ele não reinicia nada, e o `save` grava o que está valendo já na forma nova. É só isso: `save`, e só então reiniciar. Para conferir antes, `show running-config` já mostra o bloco `nat` > `cgnat` que o `save` vai gravar.

As revisões de rollback anteriores à atualização continuam na forma antiga, e o `save` não chega nelas. Voltar para uma delas depois de atualizar é recusado: o `commit check` aponta a linha na forma antiga e nada é aplicado. Se precisar voltar para a configuração de antes, volte primeiro a caixa para a versão anterior.

:::

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [Atualizar pela VTY: system upgrade](/s/wiki/doc/atualizar-pela-vty-system-upgrade-YVLZ7y8gub) | o caminho curto, com a caixa alcançando a internet |
| [Atualizar à mão, sem internet](/s/wiki/doc/atualizar-a-mao-sem-internet-9RXyew4ug5) | baixar, conferir e rodar o pacote; o que ele mexe e o que não mexe |
| [Reiniciar o dataplane e ler o show version](/s/wiki/doc/reiniciar-o-dataplane-e-ler-o-show-version-oYbDeUg7JJ) | o passo que custa alguma coisa, e como saber se a caixa já roda a versão nova |
| [A reinstalação pela mídia](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa) | quando o pacote recusa: a reinstalação, passo a passo |

## Quando o pacote recusa

A recusa vem com as duas versões da plataforma escritas: a que a caixa tem e a que a versão nova precisa. Ela acontece quando a versão nova traz também uma plataforma nova por baixo. O pacote carrega só os arquivos do produto: não instala pacote de sistema nenhum e não acessa a rede.

Nesse caso o caminho é a mídia, e ele apaga o disco. **Leia** [**A reinstalação pela mídia**](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa) **inteira antes de começar.**

# Como saber se deu certo

**Depois do pacote de atualização:**

* `show version` traz a versão nova na primeira linha, a do Prisma Routing instalado. A linha `plugin` só acompanha depois que o dataplane for reiniciado (`system dataplane restart` ou um reboot); até lá ela fica na build antiga, de propósito.
* Depois do reinício do dataplane, a linha `plugin` passa a bater com a primeira, e o parágrafo de divergência some.
* A configuração continua lá: `show running-config` traz de volta o que já estava em vigor, sem ninguém digitar nada.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.

**Depois da reinstalação:**

* O autoteste do primeiro boot sai **sem nenhuma linha** `**[FAIL]**`.
* `show version` responde com a versão nova, e a linha `plugin` bate com ela desde o primeiro boot: a caixa inteira subiu nova, então não há build antiga carregada.
* `show running-config` traz de volta o que você digitou, comparável linha a linha com a cópia do passo 2, menos os valores mascarados.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.


:::success
Autoteste sem `[FAIL]`, `show version` na versão nova e um assinante traduzindo: a troca terminou.

Se o caminho foi a reinstalação, o que **não** volta é o que não saiu da caixa antes. É por isso que os passos 2 e 3 vêm antes do 4, e não depois.

:::

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) - o instalador em detalhe, o volume de registros e o espelho em dois discos
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) - o que a trilha guarda e como conferir que ela não foi adulterada
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) - a outra mudança que custa uma parada, e como medi-la antes
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) - as contas e os papéis que o passo 6 da reinstalação recria
