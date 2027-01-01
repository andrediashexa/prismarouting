# O que o instalador pergunta

Esta página lista tudo o que o instalador pergunta e quando cada resposta é recusada. Tudo é perguntado antes de qualquer escrita.


:::info
Nenhum byte é escrito no disco antes de todas as respostas estarem coletadas e válidas.

:::

| Pergunta | Recusada quando |
|----------|-----------------|
| Disco alvo | Não é dispositivo de bloco, ou é o meio de onde o sistema deu boot |
| Hostname | Contém caracteres que um hostname não pode ter |
| Fuso horário | Não existe essa zona em `/usr/share/zoneinfo` |
| Gigabytes do volume de log | Não é número inteiro, é menor que 1 GB, ou deixaria o sistema com menos de 8 GB |
| Disco do espelho | É o disco alvo, a mídia de boot, uma partição, ou é pequeno demais para o volume de log |
| Placa de gerência | Esta máquina não tem placa com esse nome |
| Endereço de gerência | Não é `dhcp`, não é `none` e não é endereço com prefixo entre 1 e 32 |
| Gateway  | Não é endereço, não está na sub-rede do endereço, ou veio junto com `dhcp` |
| Senha de root | Está vazia, ou as duas digitações não conferem |

O volume de log e o espelho estão explicados em [Instalação: registros, espelho em dois discos e instalação não assistida](/s/wiki/doc/instalacao-registros-espelho-em-dois-discos-e-instalacao-nao-assistida-ayo16jsPqX). A rede de gerência, em [Instalação: a rede de gerência](/s/wiki/doc/instalacao-a-rede-de-gerencia-CcfLl60rrP).

# Próximo passo

[Conferir o primeiro boot](/s/wiki/doc/conferir-o-primeiro-boot-eK5slihrw5)
