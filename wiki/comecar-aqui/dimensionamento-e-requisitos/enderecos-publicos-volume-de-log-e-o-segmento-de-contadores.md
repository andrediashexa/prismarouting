# Endereços públicos, volume de log e o segmento de contadores

Quantos endereços públicos o seu número de assinantes pede, quanto log isso gera e o segmento de contadores, que derruba o dataplane quando enche. Esta página faz parte de [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).

# O segmento de contadores, que derruba o dataplane quando enche

O dataplane publica todos os contadores dele num segmento de memória de tamanho **fixo**. Cada interface que ele carrega ocupa uma parte desse segmento — cerca de 2,4 kB, mais 200 bytes por thread do dataplane —, e o segmento não cresce.

Quando ele enche, o dataplane **não recusa a interface seguinte: ele aborta**. A caixa perde o encaminhamento inteiro, de uma vez, e não escreve nenhuma explicação antes de cair.

O tamanho de fábrica é o do próprio dataplane: **32 MB**. Quanto cabe nele depende do número de threads, porque cada thread soma contadores a cada interface. Medido com subinterfaces VLAN: uma caixa de uma thread abortou depois de **7.800**, uma de três threads depois de **5.100**, e uma de oito threads — o que uma máquina de oito núcleos dá — depois de **3.300**. Com o segmento em 1 GB, uma caixa chegou a 40.000 interfaces, que foi onde a medição parou e não onde ela encontrou um limite.

**Uma caixa de CGNAT comum não chega perto disso.** Assinante não é interface: 200 mil assinantes atrás de um pool dividem um punhado de portas. Quem chega perto é quem cria **uma interface por cliente** - uma subinterface QinQ por assinante, por exemplo, ou uma sessão PPPoE, que também é uma interface.


:::info
**A caixa dimensiona esse segmento sozinha, a partir do que a configuração dela faz o dataplane carregar.** No boot ela conta as interfaces que o arquivo de configuração nomeia, o lado Linux de cada par que o dataplane mantém com o Linux, e o máximo de sessões PPPoE que a configuração permite, e reserva para cada uma **três vezes o que os contadores dela pesam** nas threads que a caixa vai rodar: uns 7,9 kB numa thread, 12,1 kB em oito. Três vezes porque crescer a tabela de contadores exige a cópia velha e a nova ao mesmo tempo, e o aborto medido chegou a 2,5 vezes o peso.

Se essas interfaces couberem nos 32 MB de fábrica, ela **não escreve nada** - reservar menos do que o dataplane já dá de graça só tiraria contadores da sua caixa. E ela nunca dá ao segmento mais de um quarto da memória que o plano de controle mantém: uma configuração que pediria mais recebe esse teto, e o ajuste de boot diz quantas interfaces ele comporta.

:::

Fora as sessões PPPoE, cujo máximo a configuração declara, o que nenhum arquivo de configuração tem é a interface criada **enquanto a caixa roda**. Se a sua topologia cria interface em tempo de execução, o número é seu e está na seção seguinte.

**O tamanho novo só vale no próximo start do dataplane.** O segmento é lido quando ele sobe e nunca cresce depois: se você criar milhares de subinterfaces numa caixa que já está ligada, elas gastam o segmento com que aquela caixa subiu. O cálculo entra no arquivo de configuração do dataplane no boot seguinte, e vale a partir dali.

O self-test de boot imprime quanto do segmento está gasto, sobre quantas interfaces, e **quem escolheu o tamanho**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

São três respostas possíveis nessa última linha: o padrão do dataplane, `chosen by prisma-routing-tune from this box's configuration` quando foi a caixa que calculou, e `set in /etc/prisma-routing/vpp-base.conf` quando foi você.

Passando da metade isso vira um aviso. Passando de três quartos vira uma **falha**, com o que acontece quando enche e com o que fazer a respeito. Três quartos, e não noventa por cento, porque o último pedaço não é aproveitável: a tabela de contadores é um bloco só de memória, e crescer significa copiá-la inteira, o que exige a cópia velha e a nova ao mesmo tempo.

## Como escolher o tamanho você mesmo

Em `/etc/prisma-routing/vpp-base.conf`, que é o arquivo base que você edita:

```
statseg {
  size 256M
}
```

Reinicie a caixa depois. O ajuste automático de boot **nunca sobrescreve** esse trecho: ele acrescenta os blocos que calcula **depois** do que está nesse arquivo, e quando existe um `statseg` seu ele não escreve nenhum - o número passa a ser inteiramente seu, inclusive se for menor do que a conta dele pediria.


:::warning
**Esse segmento é RAM que sai do resto.** Não peça 1 GB numa caixa de 6 GB por precaução. Peça o que o número de interfaces da sua topologia pede, e confira no self-test do boot seguinte quanto disso está realmente sendo usado.

:::

# Quantos endereços públicos

No **modo determinístico** todo assinante ocupa seu bloco esteja online ou não. A conta é direta:

```
endereços públicos = assinantes × block-size ÷ 64512
```

(64512 é a faixa útil de portas, de 1024 a 65535.)

| Assinantes | Bloco | Endereços | Prefixo |
|-----------:|------:|----------:|---------|
| 50\.000    | 512   | \~397     | `/23`   |
| 100\.000   | 512   | \~794     | `/22`   |
| 200\.000   | 512   | \~1.588   | `/21`   |
| 200\.000   | 256   | \~794     | `/22`   |
| 200\.000   | 1024  | \~3.175   | `/20`   |

O **modo dinâmico** aloca só para quem está usando, então cabe sobreassinatura e a necessidade cai bastante — em troca de voltar a gerar log.

## Em modo dinâmico, dimensione pelo número que o equipamento garante

Numa caixa com mais de um worker, os blocos de um pool dinâmico são **repartidos entre os workers**: cada bloco pertence a um worker só, e cada assinante sai por um worker só. Os dois repartes são calculados de formas diferentes, então nem sempre casam - um assinante pode receber "sem bloco livre" enquanto sobra bloco na fatia de outro worker.

Por isso `show cgnat pool` mostra **dois** números num pool dinâmico:

```
capacity     768 subscribers (usable 768)
             384 whatever the addresses are: blocks are sharded 2 ways and a subscriber draws only from its own worker's slice
```

* o primeiro é o **teto**: o que o pool atende se os assinantes se distribuírem perfeitamente entre os workers;
* o segundo é o **piso garantido**: o que o pool atende independentemente de quais endereços internos estejam online.

**Dimensione pelo segundo.** O primeiro depende de sorte no plano de endereçamento, e sorte não é um número de compra.

A segunda linha só aparece quando há algo a perder. Um pool com bloco sobrando para todo endereço interno não perde nada para o reparte, e nesse caso o equipamento imprime só o teto.

A distância entre os dois encolhe rápido conforme o pool cresce em relação ao número de workers. Medido, com os assinantes espalhados aleatoriamente pela faixa interna:

| Blocos no pool | Workers | Garantido | Atendidos na prática | Perda |
|---------------:|--------:|----------:|---------------------:|------:|
| 12             | 2       | 6         | \~10,6               | 11%   |
| 48             | 4       | 12        | \~43,3               | 10%   |
| 192            | 4       | 48        | \~183                | 4,5%  |
| 768            | 8       | 96        | \~742                | 3,4%  |
| 7\.936         | 8       | 992       | \~7.848              | 1,1%  |

E a perda **desaparece** quando os endereços internos são entregues em sequência a partir do início da faixa, que é o caso de um pool DHCP preenchendo de baixo para cima. Um plano de endereçamento contíguo não perde nada; um plano esburacado perde o da coluna da direita.


:::warning
A conclusão prática: em modo dinâmico, **pool pequeno com muitos workers é o pior caso**. Um pool de 12 blocos com 8 workers garante um único assinante. Se o pool é pequeno por escolha - e no modo dinâmico costuma ser, já que ele existe justamente para economizar IPv4 - prefira menos workers ou um pool maior a descobrir isso com o cliente na linha.

:::


:::info
Bloco menor economiza endereço e aperta o assinante. 512 portas atendem uso residencial comum com folga; abaixo de 256, aplicações que abrem muitas conexões simultâneas (um navegador com muitas abas, um cliente de torrent) começam a esbarrar no limite. Acompanhe com `show cgnat top` antes de reduzir.

:::

# Volume de log

Premissas explícitas, para ordem de grandeza e não para precisão: 200 mil assinantes, modo dinâmico, um bloco renegociado \~5 vezes por dia por assinante ativo, \~40 bytes por registro com o enquadramento IPFIX.

| Cenário | Registros/dia | Volume bruto/dia | Um ano |
|---------|--------------:|-----------------:|-------:|
| BPA (alocação + liberação) | \~2 milhões   | \~80 MB          | dezenas de GB |
| NAT por fluxo (referência) | \~40 milhões  | \~1,6 GB         | dezenas de TB |
| Determinístico | 0             | 0                | 0      |

## Os registros têm sistema de arquivos próprio

O instalador cria três partições — ESP, raiz e `/var/log/prisma-routing` — em vez de deixar tudo junto. O que fica no terceiro volume é a **trilha de configuração** e o **spill** do exportador: esta caixa não guarda registros de conexão, ela os exporta, e quem guarda pelo ano que o Marco Civil exige é o coletor.


:::warning
Compartilhando o sistema de arquivos com o resto, um log que enche impede a máquina de gravar a própria configuração e a própria trilha, porque ela está ocupada registrando quem se conectou a quê. Com volume próprio, um log cheio é só um log cheio.

:::

O tamanho padrão é aritmético e a conta aparece na tela: \~80 MB por dia para 200 mil assinantes em modo dinâmico, ou cerca de **29 GB por ano**. Modo determinístico não registra alocação nenhuma e quase não precisa de espaço — que é por que isso é uma pergunta e não uma constante. A raiz nunca fica com menos de 8 GB.

Em instalação não assistida, `prisma-routing.log-gb=` responde essa pergunta na linha de comando do kernel.

O volume é montado com `nofail`: uma máquina que não dá boot porque o volume de registros sumiu é uma máquina em que ninguém consegue entrar para descobrir o porquê. Por isso o self-test de boot **reporta onde os registros estão** — sem isso, uma caixa cujo volume não montou sobe caladinha gravando na raiz.

Essa tabela é o argumento comercial do CGNAT por bloco em uma linha: guardar um ano de registros passa de dezenas de terabytes para dezenas de gigabytes — ou para nada. É um argumento sobre o disco do **coletor**, não sobre o desta caixa.

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — a página que reúne este assunto
