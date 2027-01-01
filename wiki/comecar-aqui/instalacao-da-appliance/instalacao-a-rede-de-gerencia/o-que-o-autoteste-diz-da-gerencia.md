# O que o autoteste diz da gerência

Esta página explica cada linha que o autoteste de boot escreve sobre a rede de gerência. Ele lê **o mesmo arquivo** que o instalador escreveu, em todo boot, e conta o que aconteceu com ele.

| Linha no autoteste | Significado |
|--------------------|-------------|
| `[ ok ] managed on enp1s0 (dhcp)` | Com o endereço e a rota impressos embaixo |
| `[warn] enp1s0 is up with no default route` | Tem endereço, não tem rota padrão, e nenhum gateway foi pedido |
| `[FAIL] ... has an address and no default route` | **O gateway respondido não valeu.** A linha nomeia o gateway que não entrou |
| `[FAIL] ... has no address` | DHCP sem resposta, ou o `ifup` falhou |
| `[FAIL] management network: this box has no card called enp1s0` | A placa da instalação não está mais na caixa. Lista as que estão |
| `[FAIL] no management network: nothing was ever written for one` | Mídia até a 0.72.0. A linha traz os comandos que resolvem a partir daquele console |
| `[info] no management network was asked for at install time` | Respondeu `none`, e a caixa está mesmo só no console |
| `[warn] no management network was asked for, and this box is on one anyway` | Respondeu `none`, mas o Linux tem placa com endereço, e é placa que o dataplane reivindica no próximo boot |


:::success
**O endereço é impresso em todo boot.** Isso é metade do motivo de o DHCP poder ser o padrão: uma caixa cujo endereço ninguém escolheu ainda diz, para quem está de pé na frente do console serial, para onde dar `ssh`.

:::

# Próximo passo

[Mídia antiga com chave de SSH](/s/wiki/doc/midia-antiga-com-chave-de-ssh-hxKoQyjekh)
