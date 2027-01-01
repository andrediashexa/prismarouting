# Reiniciar o dataplane e ler o show version

Esta página explica o último passo de uma atualização pelo pacote: reiniciar o dataplane para que ele passe a rodar a versão nova, e como saber pelo `show version` se isso já aconteceu.


:::info
**Em poucas palavras:** o pacote troca o dataplane em disco, mas a caixa continua encaminhando com o antigo até o reinício. Compare a linha `plugin` do `show version` com a primeira linha. Quando quiser, `save` e `system dataplane restart`. Isso derruba todas as sessões.

:::

# O dataplane antigo continua rodando

O pacote troca o dataplane **em disco** e não reinicia nada. Até o próximo reinício do dataplane, a caixa continua traduzindo com o dataplane antigo, que já estava carregado na memória.

Esse é o passo que custa alguma coisa, e a hora é sua.

# Como ler o `show version`

Quem conta essa história é a linha `plugin`, e **não** a linha `dataplane`. A tela tem, nesta ordem:

| Linha | O que mostra |
|-------|--------------|
| a primeira | a versão do Prisma Routing instalado |
| `dataplane:` | a versão do próprio VPP (o motor do dataplane); não se mexe numa troca de versão do Prisma Routing |
| `plugin:` | a build com que o dataplane foi carregado no último boot; é esta que fica para trás |
| `routing:` | a versão do FRR |
| `daemons:` | os daemons de roteamento que estão rodando |

Compare a linha `plugin` com o número da **primeira** linha:

* quando as duas discordam, a caixa diz isso em voz alta, com um parágrafo embaixo da linha `plugin` explicando que só um reinício do dataplane as iguala;
* quando concordam, ela não diz nada, que é o estado normal.

A linha `plugin` responde de quatro jeitos, e três deles não são divergência: que a build é tal, que o dataplane não está respondendo, que o dataplane respondeu e não informa build nenhuma, ou que não há com o que comparar.

Enquanto a linha `plugin` estiver atrás da primeira, a caixa está rodando um produto novo com um dataplane antigo. É um estado válido e previsto, mas não é onde a caixa deve passar a semana.

# Reiniciar o dataplane


:::warning
**Reiniciar o dataplane derruba todas as sessões e todos os blocos de portas.** Cada assinante atrás da caixa volta a ser traduzido do zero. É rápido, mas não é de graça, e é por isso que o pacote não faz isso por conta própria.

Um reboot da caixa faz a mesma coisa. Nos dois casos a parada é ordenada: antes de sair, o dataplane fecha no log cada bloco que segurava.

:::


1. Na hora escolhida, salve e reinicie pela própria VTY:

   ```
   prisma> save
   prisma> system dataplane restart
   ```
2. O comando diz o que custa antes de agir e então age, sem perguntar. Ele roda de novo o ajuste de tuning, sobe o dataplane nas imagens e no plugin da versão nova e reaplica a configuração **salva** quando ele volta. Por isso o `save` antes.
3. Quando termina, `show interface` diz quando a caixa voltou a encaminhar.

O fim do próprio `upgrade` lista as mesmas opções, com o custo de cada uma.

# Como saber se deu certo

* `show version`: a linha `plugin` bate com a primeira, e o parágrafo de divergência sumiu.
* `show running-config` traz o que já estava em vigor.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.

# Ver também

* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — a visão geral
* [Quando a caixa para ou cai](/s/wiki/doc/quando-a-caixa-para-ou-cai-jy79hlsmGZ) — o que acontece com os registros numa parada ordenada
