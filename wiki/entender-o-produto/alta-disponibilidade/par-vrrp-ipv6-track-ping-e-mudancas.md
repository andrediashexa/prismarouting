# Par VRRP: IPv6, track, ping e mudanças

Esta página reúne as regras do roteador virtual que mais pegam na prática: IPv6 e NAT64, o `track`, o ping no endereço virtual, o tempo de troca e o que acontece quando você muda um roteador.


:::info
**Em poucas palavras:** o IPv6 entra sob o mesmo `vrid`; o `track` precisa levar a prioridade abaixo da parceira; monitore o endereço próprio, não o virtual; e mudar um roteador virtual que já existe causa duas trocas.

:::

# IPv6 e um pool NAT64 no par

Um endereço IPv6 sob o mesmo `vrrp <vrid>` (primeiro um link-local, depois o global) cria o roteador virtual IPv6 daquele id ao lado do IPv4. Ele tem a mesma prioridade, o mesmo `track` e a mesma preempção.

É isso que faz um pool NAT64 trocar de caixa: o gateway dos assinantes IPv6 acompanha a caixa que segura os endereços públicos.

* O MAC virtual do IPv6 é `00:00:5e:00:02:<vrid>`.
* O `commit check` recusa um roteador IPv6 sem link-local.
* O `commit check` avisa quando um par tem pool NAT64 e nenhum roteador IPv6.

# `track`: a falha que o resto não cobre

Uma caixa com o uplink arrancado continua viva e continua anunciando. Ela segura o endereço do gateway e não alcança nada. Com `track`, a prioridade cai pelo decremento e a parceira assume.

* Escolha o decremento de forma que a queda leve a prioridade **abaixo** da da outra (200 − 150 = 50, abaixo de 100).
* Um roteador só enxerga como no ar uma interface rastreada que tenha endereço da família dele.
* Para o roteador IPv6, a caixa habilita IPv6 sozinha na interface rastreada.
* Para o IPv4, a interface rastreada precisa de endereço IPv4, e o `commit check` avisa quando falta.

# O endereço virtual não responde ping

Quem não é dono do endereço não responde ICMP por ele. É o padrão da RFC 5798 (seção 6.4.3).

* O monitoramento deve pingar o endereço **próprio** de cada caixa: é ele que diz se aquela caixa está viva.
* O endereço virtual só diz qual das duas está com ele.
* Encaminhar **através** dele funciona normalmente.

# Tempo, preempção e mudanças

* **Intervalo de anúncio:** não é configurável. É o padrão de um segundo da RFC, o que põe uma troca em torno de três segundos e meio. Ele precisa ser igual nas duas caixas, e um ajuste por caixa seria um jeito por caixa de errar.
* **Preempção ligada:** a prioridade da configuração decide. Uma caixa que volta retoma o serviço: o par termina onde a configuração diz, não onde a última falha o deixou.
* `**commit check**`**:** recusa o que o `commit` não conseguiria aplicar: um roteador virtual sem endereço, e um `track` ou um `vrrp` numa interface que o dataplane não tem.


:::warning
**Mudar um roteador virtual é uma troca, não um ajuste.** Um roteador virtual não se edita no lugar. Qualquer campo alterado num roteador que já existe faz a caixa parar de anunciar enquanto ele é refeito. A parceira assume o endereço e a preempção o devolve: duas eleições, a poucos segundos uma da outra, e as conexões em curso caem nas duas. O `commit` diz isso antes de aplicar. Criar um roteador novo não custa nada, porque não há endereço a perder.

:::

# Próximo passo

* [O que o teste de aceitação mede](/s/wiki/doc/o-que-o-teste-de-aceitacao-mede-EvOmKd42oO)
