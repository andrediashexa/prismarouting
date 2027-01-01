# Baixar a ISO e conferir

Esta página diz onde baixar a ISO, qual arquivo usar para uma máquina nova e qual usar para atualizar uma caixa já instalada.

# ISO ou pacote de atualização

A ISO fica em <https://prismarouting.com.br/releases/>, na pasta da versão, com o `sha256` ao lado. Nem toda versão traz ISO: as que só trazem o pacote de atualização são correções que se aplicam por cima de uma caixa já instalada.

Por isso a pasta <https://prismarouting.com.br/releases/latest/> oferece **duas** coisas, cada uma com o seu `sha256`:

| Arquivo | Para quê |
|---------|----------|
| A **ISO mais nova** (`prisma-routing-<versão>.iso`) | É a que se grava para uma máquina nova |
| O **pacote de atualização mais novo** (`prisma-routing-<versão>-upgrade.tar.gz`) | É o que se aplica depois |

Depois de uma versão só de correção, os dois têm números diferentes, e isso é o esperado. A ISO é da última versão completa e o pacote é da correção mais recente.

# Para uma máquina nova


1. Baixe a ISO de `latest/`.
2. Confira antes de gravar: `sha256sum -c prisma-routing-<versão>.iso.sha256` tem que responder `OK`.
3. Grave e instale.

# Depois de instalada

Leve a caixa para a versão mais nova pela própria VTY:

```
prisma> system upgrade
prisma> system upgrade <versão>
```

* Sem versão, ele só diz qual versão a caixa roda e qual é a mais nova publicada.
* Com versão, ele baixa o pacote do diretório público, recusa o pacote se ele não bater com o `sha256` e aplica.

O resto, inclusive o `save` antes do próximo reboot, está em [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X).

# Próximo passo

[O comando install e a escolha do disco](/s/wiki/doc/o-comando-install-e-a-escolha-do-disco-fBxkzBOCIb)
