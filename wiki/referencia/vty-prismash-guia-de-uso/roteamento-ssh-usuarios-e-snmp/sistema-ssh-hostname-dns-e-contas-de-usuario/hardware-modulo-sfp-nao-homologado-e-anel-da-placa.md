# Hardware: módulo SFP+ não homologado e anel da placa

Esta página mostra dois ajustes de hardware em `system` > `hardware`: aceitar um módulo SFP+ de terceiros numa placa Intel ixgbe, e aumentar o anel de recepção ou transmissão da placa. Os dois valem só a partir do próximo boot.


:::info
**Em poucas palavras:** `unsupported-sfp allow` faz a placa ixgbe aceitar um módulo que a Intel não homologou. `rx-ring` e `tx-ring` aumentam o anel da placa quando `rx-miss` ou `tx-error` crescem sem o enlace estar saturado. Rode `save` antes de reiniciar.

:::

# Módulo SFP+ não homologado numa placa ixgbe

O driver `ixgbe` (Intel X520, X540, X550 e família) recusa a placa inteira quando o módulo SFP+ não está na lista dele. A placa some do Linux e não chega ao dataplane, e o journal do boot diz:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

Com módulo de terceiros, que é comum, ou com um módulo que às vezes é lido errado, ligue a aceitação:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

* Vale a partir do próximo boot: a caixa põe `ixgbe.allow_unsupported_sfp=1` na linha de comando do kernel, que o driver lê quando carrega.
* `show system hardware` mostra o que está configurado e o que o boot atual tem.
* A Intel avisa que um módulo que ela não testou pode ser instável; por isso vem desligado. `no unsupported-sfp` volta ao padrão, que recusa.

# O anel da placa: `rx-ring` e `tx-ring`

Cada fila de cada placa tem um anel de recepção e um de transmissão, medidos em **descritores**: quantos pacotes a placa guarda enquanto o dataplane não os busca (RX) ou enquanto ela não consegue enviá-los (TX). Pense numa fila de espera: um anel maior aguenta mais gente chegando de uma vez.

O padrão do driver é 1024. Um anel maior absorve rajadas curtas ao custo de um pouco de memória. É o que se tenta primeiro quando o `rx-miss` ou o `tx-error` de `show interface` crescem sem o enlace estar saturado.

## Exemplo

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

## O que cada placa aceita

Um número que a placa instalada não aceita é recusado na hora, dizendo o que ela aceita:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Placa | O que o anel aceita |
|-------|---------------------|
| Intel X520, X540, X550 e família (`ixgbe`) | de 64 a 8192, múltiplo de 8 |
| Intel X710, XL710 e família (`i40e`) | de 64 a 8160, múltiplo de 32 |
| Mellanox ConnectX (`mlx5`) | potência de 2, de 64 até o máximo que o firmware da placa informa |

* Com mais de uma placa entregue ao dataplane, o número vale para todas, e a caixa aplica o limite da mais restrita.
* Uma placa que a tabela não conhece é tratada com o que todas as famílias aceitam, uma potência de 2 de 64 a 4096, e a tela diz que não a conhece.

## Quando passa a valer

O anel é lido quando o dataplane começa, então vale a partir do próximo boot: o `commit` grava o número e **não reinicia nada**.


:::warning
**Só vale se o arquivo for salvo.** O boot reaplica o arquivo salvo, e um arquivo que não tem o anel o desfaz. Rode `save` antes de reiniciar; o `commit` avisa quando falta.

Reiniciar o dataplane para de encaminhar e descarta o bloco de portas e as sessões de **todos** os assinantes. Faça numa janela.

:::

# Como saber se deu certo

`show system hardware` diz quais placas o dataplane pegou, o que cada uma aceita e o que está configurado:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

Para saber se o anel maior ajudou, compare a **taxa** do `tx-error` (o quanto subiu, dividido pelos pacotes enviados no mesmo intervalo) antes e depois, no mesmo horário de tráfego. O contador sozinho só cresce e não diz nada.

# Próximo passo

* [Mandar o registro de eventos para um syslog](/s/wiki/doc/mandar-o-registro-de-eventos-para-um-syslog-upsUgczih7)
