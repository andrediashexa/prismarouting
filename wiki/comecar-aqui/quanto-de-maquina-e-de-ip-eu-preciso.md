# Quanto de máquina e de IP eu preciso?

A conta rápida para quem avalia o produto ou vai comprar a máquina: o mínimo de hardware, quantos endereços públicos o seu número de assinantes exige e quanto log isso gera. O detalhe, com núcleos, memória e buffers, está em [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).


:::info
**Em poucas palavras:** 6 GB de RAM (8 GB recomendado), CPU com SSE4.2, uma placa de rede e 8 GB de raiz mais o volume de log. No modo determinístico, os endereços públicos saem de uma conta simples e o log de alocação é zero.

:::

# A máquina

| Recurso | Mínimo | Por quê |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | Com menos, a caixa sobe e não encaminha: medido com 4 GB, o dataplane fica sem placa nenhuma |
| CPU     | **SSE4.2** | O binário do VPP (o motor de encaminhamento) assume SSE4.2 e usa AVX quando existe |
| Placas de rede | **1**  | Uma basta: a caixa entrega essa placa ao dataplane levando o endereço de gerência junto. Duas é o formato de uma appliance no rack |
| Disco   | **raiz de 8 GB, mais o volume de log** | O instalador nunca deixa a raiz com menos de 8 GB. O volume de log tem 30 GB por padrão e pode ser menor |


:::warning
**Abaixo de 6 GB a caixa não encaminha.** Numa VM de 4 GB ela sobe no perfil conservador, sem hugepages (páginas grandes de memória que o dataplane usa para achar cada pacote mais rápido), e o dataplane não recebe placa nenhuma.

:::

# Quantos endereços públicos

Primeiro escolha o modo do CGNAT:

* **Tem endereço público para todos os assinantes ao mesmo tempo?** Use `mode deterministic`. Cada assinante recebe sempre o mesmo bloco de portas, calculado por uma conta. Não há log de alocação: a prova de quem usava cada porta é a própria configuração.
* **Não tem?** Use `mode bpa` (alocação de blocos de portas, dinâmica). Ele permite sobreassinatura, mas gera um registro IPFIX (o formato padrão de log de fluxo) por bloco.

## No modo determinístico

Todo assinante ocupa o seu bloco, esteja online ou não. A conta é direta:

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

## No modo dinâmico

O **modo dinâmico** aloca só para quem está usando. Por isso cabe sobreassinatura e a necessidade de endereços cai bastante, em troca de voltar a gerar log. Nesse modo, dimensione pelo número que o equipamento garante, e não pelo teto. [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) explica a diferença.

# Quanto log

As premissas, para ordem de grandeza e não para precisão: 200 mil assinantes, modo dinâmico, um bloco renegociado \~5 vezes por dia por assinante ativo, \~40 bytes por registro com o enquadramento IPFIX.

| Cenário | Registros/dia | Volume bruto/dia | Um ano |
|---------|--------------:|-----------------:|-------:|
| BPA (alocação + liberação) | \~2 milhões   | \~80 MB          | dezenas de GB |
| NAT por fluxo (referência) | \~40 milhões  | \~1,6 GB         | dezenas de TB |
| Determinístico | 0             | 0                | 0      |

Guardar um ano de registros passa de dezenas de terabytes para dezenas de gigabytes, ou para nada. Isso pesa no disco do **coletor** (o servidor que recebe e guarda os logs), não no desta caixa.

# Como saber se deu certo

Depois de instalar, o autoteste do boot (self-test) mostra a RAM, o conjunto de instruções, o VPP, o estado do ajuste, o FRR e os pools configurados. Se ele diz pronto, sem aviso de instrução ausente e sem contador de reinício subindo, a máquina está dimensionada para o que você pediu dela.

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): núcleos, memória, buffers e o detalhe de cada conta
* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7): da ISO ao prompt
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): onde `block-size` e o modo são escolhidos
