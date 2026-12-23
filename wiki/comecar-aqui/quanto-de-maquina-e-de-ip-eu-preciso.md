# Quanto de máquina e de IP eu preciso?

A conta rápida para quem avalia o produto ou vai comprar a máquina: o mínimo de hardware, quantos endereços públicos o seu número de assinantes exige e quanto log isso gera. O detalhe, com núcleos, memória e buffers, está em [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).

## A máquina

| Recurso | Mínimo | Por quê |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | com menos, a caixa sobe e não encaminha: medido com 4 GB, o dataplane fica sem placa nenhuma |
| CPU     | **SSE4.2** | o binário do VPP assume SSE4.2 e usa AVX quando existe |
| Placas de rede | **1**  | uma basta, e a caixa entrega essa mesma placa ao dataplane levando o endereço de gerência junto; duas é o formato de uma appliance no rack |
| Disco   | **raiz de 8 GB, mais o volume de log** | o instalador nunca deixa a raiz com menos de 8 GB; o volume de log tem 30 GB por padrão e pode ser menor |


:::warning
**Abaixo de 6 GB a caixa não encaminha.** Numa VM de 4 GB ela sobe no perfil conservador, sem hugepages, e o dataplane não recebe placa nenhuma.

:::

## Quantos endereços públicos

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

O **modo dinâmico** aloca só para quem está usando, então cabe sobreassinatura e a necessidade cai bastante — em troca de voltar a gerar log. Nesse modo, dimensione pelo número que o equipamento garante e não pelo teto: [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) explica a diferença.

```mermaid
flowchart TD
    Q{"Tem endereço público para<br/>TODOS os assinantes ao mesmo tempo?"}
    Q -->|Sim| DET["mode deterministic<br/>zero log de alocação<br/>a prova é a configuração"]
    Q -->|Não| DIN["mode bpa<br/>sobreassinatura possível<br/>um registro IPFIX por bloco"]
```

## Quanto log

Premissas explícitas, para ordem de grandeza e não para precisão: 200 mil assinantes, modo dinâmico, um bloco renegociado \~5 vezes por dia por assinante ativo, \~40 bytes por registro com o enquadramento IPFIX.

| Cenário | Registros/dia | Volume bruto/dia | Um ano |
|---------|--------------:|-----------------:|-------:|
| BPA (alocação + liberação) | \~2 milhões   | \~80 MB          | dezenas de GB |
| NAT por fluxo (referência) | \~40 milhões  | \~1,6 GB         | dezenas de TB |
| Determinístico | 0             | 0                | 0      |

Guardar um ano de registros passa de dezenas de terabytes para dezenas de gigabytes, ou para nada. É um argumento sobre o disco do **coletor**, não sobre o desta caixa.

# Como conferir

Depois de instalar, o self-test do boot reporta RAM, conjunto de instruções, VPP, estado do ajuste, FRR e os pools configurados. Pronto, sem aviso de instrução ausente e sem contador de reinício subindo: a máquina está dimensionada para o que você pediu dela.

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — núcleos, memória, buffers e o detalhe de cada conta
* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — da ISO ao prompt
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — onde `block-size` e o modo são escolhidos
