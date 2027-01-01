# Mídia antiga com chave de SSH

Esta página explica o aviso que a instalação dá quando a mídia traz chaves de host do SSH. As **chaves de host** são o que identifica a caixa para quem se conecta por SSH: devem ser únicas por caixa.

# O problema das mídias antigas

Mídias antigas deste produto vinham com as chaves de host do SSH já prontas dentro da imagem. Toda caixa instalada de uma dessas mídias respondia com a mesma chave, e a metade privada dela está na própria mídia.

# O que a instalação faz

Essas chaves não vão para o disco: a instalação apaga o que veio na mídia e gera um par novo, desta caixa. Quando a mídia carrega chaves, ela diz isso no console:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```

Mídia nova não carrega chave nenhuma, e nesse caso a instalação não diz nada disso.


:::warning
**A caixa recém-instalada está limpa; o aviso é sobre a mídia.** As outras caixas que foram instaladas dessa mesma mídia continuam respondendo com aquela chave até alguém gerar chaves novas em cada uma. O procedimento, e o que ele custa a quem administra, estão em [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt), na seção sobre o autoteste dizer que as chaves SSH não foram geradas na caixa.

:::

# Ver também

* Volte para [Instalação: a rede de gerência](/s/wiki/doc/instalacao-a-rede-de-gerencia-CcfLl60rrP)
