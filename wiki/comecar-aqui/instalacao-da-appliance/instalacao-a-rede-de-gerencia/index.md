# Instalação: a rede de gerência

Esta página explica como a instalação configura a rede de gerência (a placa e o endereço pelos quais você administra a caixa) e o que ela avisa de uma mídia antiga. Ela faz parte de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

**Uma appliance que não pode ser alcançada depois de reiniciar não é uma appliance.** Por isso o instalador pergunta, junto com as outras perguntas e antes de qualquer escrita, **em qual placa** a caixa é gerenciada e **como ela é endereçada**.


:::info
**Em poucas palavras:** o padrão é `none`, e a caixa nova é configurada no console. Responda uma placa só se a caixa vai ser alcançada pela rede depois do reboot: aquela placa passa a ser a única que o dataplane (a parte que encaminha os pacotes) não toma para si.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Responder a placa e o endereço de gerência](/s/wiki/doc/responder-a-placa-e-o-endereco-de-gerencia-gYnur9sr44) | A lista de placas, o endereço, o gateway e os padrões |
| [Responder none: quem fica com as placas](/s/wiki/doc/responder-none-quem-fica-com-as-placas-565t8JS7Ir) | O que `none` decide, e como guardar uma placa para o Linux depois |
| [O que o autoteste diz da gerência](/s/wiki/doc/o-que-o-autoteste-diz-da-gerencia-3C5s4ukwAJ) | Cada linha do autoteste de boot sobre a rede de gerência |
| [Mídia antiga com chave de SSH](/s/wiki/doc/midia-antiga-com-chave-de-ssh-hxKoQyjekh) | O aviso de chaves de host na mídia, e o que ele quer dizer |

# Como saber se deu certo

No primeiro boot sem a mídia, o autoteste mostra `[ ok ] managed on <placa>` com o endereço e a rota embaixo, ou `[info] no management network was asked for at install time` se você respondeu `none`.

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5): a página que reúne este assunto
* [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz): qual placa a caixa toma sozinha
