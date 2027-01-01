# Operar o par no dia a dia

Esta página reúne os cuidados de rotina com um par ativo/standby já montado.


:::info
**Em poucas palavras:** configuração idêntica e versionada, `peer.conf` sempre recopiado, `show cgnat ha` depois de toda alteração e monitoramento no endereço **próprio** de cada caixa.

:::

# Cuidados de rotina

* **Mantenha a configuração das duas caixas idêntica e versionada.** Copie o `peer.conf` de novo sempre que alterar a parceira: a recusa do `commit` só enxerga o que o arquivo diz, e o arquivo tem idade.
* **Confira com** `**show cgnat ha**` **depois de toda alteração.** Ele mostra o papel de cada roteador virtual, o MAC virtual, a prioridade que a caixa está **anunciando** e se as duas mapeiam igual. A prioridade anunciada não é a configurada quando algo rastreado está fora: uma caixa anunciando menos do que foi configurada tem um cabo fora, não um problema de VRRP.
* **Para olhar uma porta só**, `show interface <nome>` diz se aquela porta está segurando o endereço de serviço ou esperando.
* **No boot**, o self-test do console diz se os roteadores virtuais do arquivo salvo estão de fato no dataplane, e quantos estão segurando endereço e quantos estão de reserva. Um `vrrp` que o dataplane recusou não aparece em `show running-config`; sem essa linha do self-test, a parceira ficaria sozinha sem ninguém saber.
* **Para tirar de manutenção a caixa que está com o serviço**, siga a receita *Fazer manutenção numa caixa que faz par*, em [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): baixar a prioridade, conferir nas duas caixas, trabalhar, restaurar.
* **Trate uma troca como uma janela:** os assinantes voltam nos mesmos endereços, mas as conexões em curso caem.
* **Monitore o endereço próprio de cada caixa**, não o virtual.
* **Se você opera BPA (modo dinâmico)**, lembre que o bloco **não** é reproduzível por fórmula: ali o failover muda de fato o bloco do assinante.

# Ver também

* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — a visão geral
* [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG) — os passos, na ordem, com o que conferir em cada um
