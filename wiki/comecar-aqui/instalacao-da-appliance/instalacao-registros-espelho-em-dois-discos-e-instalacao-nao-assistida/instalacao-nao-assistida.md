# Instalação não assistida

Esta página mostra como instalar sem responder perguntas no console, para laboratório, teste de boot e PXE. As respostas vêm da linha de comando do kernel ou de um arquivo.


:::info
**Em poucas palavras:** prefira o arquivo de respostas. Ele tira a senha da linha de comando do kernel, onde qualquer processo da mídia consegue lê-la.

:::

# Os parâmetros da linha de comando do kernel

| Parâmetro | Efeito |
|-----------|--------|
| `prisma-routing.install` | Pergunta tudo no console |
| `prisma-routing.install=/dev/vda` | Usa esse disco, ainda perguntando o resto |
| `prisma-routing.hostname=<nome>` | Responde a pergunta do hostname |
| `prisma-routing.timezone=<zona>` | Responde a pergunta do fuso |
| `prisma-routing.password=<senha>` | Responde a pergunta da senha de root |
| `prisma-routing.log-gb=<n>` | Gigabytes para os registros de conexão |
| `prisma-routing.mirror=<disco>` | Espelha os registros nesse segundo disco |
| `prisma-routing.mgmt-interface=<placa>` | Placa pela qual a caixa é gerenciada |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, ou `none` |
| `prisma-routing.mgmt-gateway=<ip>` | Só com endereço estático |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | Só com endereço estático |
| `prisma-routing.answers[=<arquivo>]` | Lê as respostas de um arquivo (seção seguinte) |
| `prisma-routing.yes` | Pula as confirmações e depois **desliga a máquina** |


:::warning
**Atenção com** `**prisma-routing.password**`**:** a linha de comando do kernel fica legível para todos em `/proc/cmdline` durante toda a vida do sistema que deu boot. Ela não sobrevive para a máquina instalada, mas qualquer um logado no meio durante a instalação consegue lê-la. Para instalação presencial, deixe de fora e responda no prompt. Para instalação não assistida, use o arquivo de respostas.

:::

## O que `prisma-routing.yes` faz sozinho

* **Rede de gerência:** fica `none`, e o instalador diz isso. Uma instalação não assistida que quer rede de gerência passa `prisma-routing.mgmt-address=`, e aí o instalador usa a placa pela qual a mídia está alcançando a rede. Ou passe `prisma-routing.mgmt-interface=` para escolher outra.
* **Volume de log:** sem `prisma-routing.log-gb`, o instalador toma o padrão **e diz que tomou**. Uma instalação não assistida não tem console de onde responder, e uma pergunta que ninguém pode responder é uma instalação pendurada.
* **Desligamento ao final:** não é conveniência. Sem ele a máquina fica num prompt de login até alguém desligá-la, e a mensagem de conclusão sai truncada.

# Respostas num arquivo

É o caminho recomendado: as mesmas respostas, a senha entre elas, lidas de um arquivo em vez de publicadas para todo processo da mídia.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <a senha de root desta caixa>
yes      = yes
```

* `prisma-routing.answers` sem valor lê `prisma-routing.answers` na raiz da mídia. Com valor, lê o caminho dado.
* As chaves são `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` e `yes`, com o mesmo significado dos parâmetros acima.

| Regra | Por quê |
|-------|---------|
| Chave desconhecida é **recusada**, não ignorada | Um `password` digitado errado seria uma instalação parada numa pergunta sem console para responder |
| Arquivo que não existe é recusado | Cair nas perguntas é o mesmo travamento por outro caminho |
| Resposta dada na linha de comando **vence** o arquivo | A linha é digitada para este boot; o arquivo viaja com a mídia para toda instalação |
| `#` só começa comentário no **início** da linha | Uma senha pode conter `#`, e cortá-la ali instalaria uma caixa com um pedaço da senha |
| A senha nunca é impressa, nem num erro | Uma linha que não foi entendida é citada pelo número, não pelo conteúdo |


:::warning
**O arquivo é uma credencial.** Ele tira a senha de `/proc/cmdline` e a põe na mídia: quem lê a mídia lê a senha, e a instalação diz isso no console. Nenhuma ISO publicada traz arquivo de respostas. Escreva o seu na mídia que você usa e guarde essa mídia como guardaria a senha. O arquivo não é copiado para a caixa instalada.

:::

# Como saber se deu certo

A máquina instala sem parar em nenhuma pergunta e desliga sozinha no fim. No boot seguinte, sem a mídia, confira o que diz [Conferir o primeiro boot](/s/wiki/doc/conferir-o-primeiro-boot-eK5slihrw5).

# Ver também

* Volte para [Instalação: registros, espelho em dois discos e instalação não assistida](/s/wiki/doc/instalacao-registros-espelho-em-dois-discos-e-instalacao-nao-assistida-ayo16jsPqX)
