# O que o teste de aceitação mede

Esta página mostra o que foi testado no par ativo/standby, quanto tempo a troca levou e o que ficou fora do teste. Útil para quem precisa justificar o desenho.


:::info
**Em poucas palavras:** as três formas de perder a caixa ativa foram testadas e o serviço volta em cerca de 3 a 4 segundos, no mesmo endereço público e no mesmo bloco. **Conexões em curso caem.**

:::

# Como o teste foi feito

A verificação de aceitação foi escrita **antes** da implementação, para que a implementação fosse julgada contra o requisito, e não o contrário. Todas as 22 conferências dela passam.

| O que foi medido | Resultado |
|------------------|-----------|
| O tráfego traduzido do assinante através do endereço de serviço, antes de qualquer falha | Funciona, e o lado de fora vê o endereço e o bloco que a fórmula dá |
| **Uplink arrancado**, com a caixa viva e segurando o endereço do assinante | Sobrevive: o `track` derruba a prioridade e a parceira assume, no mesmo endereço público e numa porta do mesmo bloco |
| **Dataplane parado** do jeito que o próprio serviço para | Sobrevive, em torno de quatro segundos |
| **Dataplane morto** com SIGKILL | Sobrevive, em torno de três segundos |
| Uma conexão TCP em curso na troca | **Cai**, e uma nova do mesmo assinante pega o mesmo endereço e o mesmo bloco |

Com um pool NAT64 e um assinante só IPv6, as mesmas três falhas foram medidas. O serviço volta em cerca de 3 a 4 segundos, no mesmo endereço público e no mesmo bloco, e as conexões em curso caem do mesmo jeito.


:::warning
A última linha da tabela é a promessa do par dita ao contrário: ninguém deve ler uma execução verde como "as conexões sobreviveram".

:::

# O que não foi medido

Se a placa de rede real avisa que o cabo saiu. A interface de laboratório não avisa, então o laboratório derruba a porta no dataplane também. Esse é o estado que uma placa com o cabo fora reporta em hardware.

# Próximo passo

* [Conferir se as duas caixas concordam](/s/wiki/doc/conferir-se-as-duas-caixas-concordam-Q5ulzq8qlE)
