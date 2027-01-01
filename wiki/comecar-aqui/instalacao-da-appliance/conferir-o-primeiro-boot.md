# Conferir o primeiro boot

Esta página diz o que olhar no primeiro boot sem a mídia para saber que a instalação está válida.

# O que o console deve mostrar

* O relatório do self-test, **sem nenhuma linha** `**[FAIL]**`.
* Entre elas, `binary API registered, so pools can be configured`. Sem ela a caixa roteia e responde, e nenhum pool pode ser criado.
* Se você respondeu uma placa de gerência: uma linha `managed on <placa>` com o endereço embaixo dela. É por ali que você chega na caixa sem voltar ao console. Se respondeu `none`: a linha `[info] no management network was asked for at install time`.
* `the dataplane runs in a container on this box` e `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table`.

## O que a linha do backplane quer dizer

A caixa instalada roda em containers o dataplane, o roteamento, o plano de gerência (onde fica a VTY) e o exportador de registros do CGNAT. O plano de gerência fala com o sistema por uma rede interna em `128.0.0.0/8`, que fica numa tabela de rotas própria (uma VRF, uma tabela de rotas separada da principal). Por isso os endereços reais em `128.x` continuam alcançáveis, pela caixa e pelos assinantes.

# O que conferir na VTY

* `show version` responde com a versão do Prisma Routing, do dataplane e do roteamento.
* Você consegue entrar com a senha definida durante a instalação.


:::info
A mídia de cada versão é instalada em disco e bootada sem a mídia antes de ser publicada. Bootar a imagem live prova que ela dá boot, não que ela produz uma appliance que funciona.

:::

# Como saber se deu certo


:::success
Self-test **sem** `[FAIL]` e `show version` respondendo: a instalação está válida. "Pronto" sozinho não basta: é a linha da API binária que diz que um pool pode ser criado. O próximo passo é [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::
