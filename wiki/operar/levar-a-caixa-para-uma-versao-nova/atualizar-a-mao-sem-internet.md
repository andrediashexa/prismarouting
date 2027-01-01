# Atualizar à mão, sem internet

Esta página traz o mesmo processo do `system upgrade`, feito à mão, para uma caixa que não alcança a internet ou para voltar de versão.


:::info
**Em poucas palavras:** anote a versão, baixe o pacote e o `sha256`, confira, descompacte e rode `sudo sh upgrade`. Se a plataforma não bater, nada é escrito. A sua configuração não é tocada (com uma exceção na MTU, ao passar para a 0.152.1).

:::

# Passo a passo

## 1. Anote a versão que está rodando

```
prisma> show version
```

Guarde a saída inteira no chamado de mudança. Ela diz de onde a caixa veio, e é com ela que você compara no fim.

## 2. Baixe o pacote da versão nova

Cada versão fica em uma pasta própria em <https://prismarouting.com.br/releases/>, com o pacote e o `sha256` dele lado a lado. Na própria caixa, trocando `<versão>` pelo número:

```
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<versão>-upgrade.tar.gz.sha256
```

Só continue se a última linha terminar em `OK`. Qualquer outra resposta quer dizer que o arquivo que chegou não é o que foi publicado. Baixe de novo e não rode o pacote.

Sobre a pasta de versões:

* A pasta `latest/` oferece sempre o pacote de atualização mais novo e, ao lado dele, a ISO mais nova, cada um com o seu `sha256`.
* A mídia de instalação só existe para as versões completas. Uma versão que muda só o terceiro número publica apenas o pacote de atualização, e então a ISO em `latest/` é a da última versão completa.
* É isso que os números querem dizer: uma versão que muda só o terceiro número muda só o que o pacote leva. O kernel, o VPP (o motor do dataplane), o FRR (o roteamento) e a própria mídia só mudam numa versão que muda o primeiro ou o segundo número.
* A pasta tem todas as versões que ainda sabem atualizar uma caixa, a partir da 0.79.0, a primeira com o nome atual. Nas versões de 0.79.0 a 0.82.0, o `sha256` foi calculado quando o arquivo foi copiado para lá, porque essas versões foram publicadas sem ele.

## 3. Descompacte e rode

```
tar xzf prisma-routing-<versão>-upgrade.tar.gz
cd prisma-routing-<versão>-upgrade
sudo sh upgrade
```

O pacote confere a plataforma da caixa, troca os arquivos do produto e diz, arquivo por arquivo, o que escreveu. Se a plataforma não bater, ele para aí mesmo e **nada foi escrito**: a caixa continua exatamente a que era antes do comando.

## 4. Salve

Rode `save` antes de qualquer reinício (veja o aviso em [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X)).

## 5. Escolha quando reiniciar o dataplane

Veja [Reiniciar o dataplane e ler o show version](/s/wiki/doc/reiniciar-o-dataplane-e-ler-o-show-version-oYbDeUg7JJ).

# O que o pacote mexe e o que não mexe


:::info
**A configuração não é tocada.** `/etc/prisma-routing/prisma-routing.conf`, as revisões de rollback e o ajuste de tuning que você editou continuam onde estavam. O pacote reescreve os arquivos do produto, não os seus.

:::

## A exceção: a MTU, ao passar para a 0.152.1

A **MTU** é o tamanho máximo de pacote que uma interface aceita. Até a 0.152.1, uma interface sem `mtu` subia em 9000; dali em diante sobe em 1500. Para a caixa continuar como estava, o pacote faz uma vez, ao passar para a 0.152.1 vindo de uma versão anterior:

* escreve `mtu 9000` em toda interface da configuração salva que não tinha `mtu` (e nas revisões de rollback, mantendo as datas delas);
* diz quais foram na saída, no bloco `==> interface MTUs`;
* registra no `show log` a linha "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." com a lista;
* deixa `/etc/prisma-routing/mtu-9000-kept`: com esse arquivo, a placa continua aceitando quadros de até 9000, como antes.

Um `no mtu` seu depois disso é respeitado e não volta: a interface vai para 1500.

# Próximo passo

[Reiniciar o dataplane e ler o show version](/s/wiki/doc/reiniciar-o-dataplane-e-ler-o-show-version-oYbDeUg7JJ)
