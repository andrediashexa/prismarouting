# API de gerência: o que ela oferece

Esta página resume o que a API de gerência gRPC lê, escreve e acompanha ao vivo, e em que versão cada coisa chegou. Para os detalhes de quem escreve o cliente, veja [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs).

# Configurar

Abrir uma cópia da configuração (o candidato), editar com as linhas da VTY, comparar, validar, aplicar (inclusive com confirmação), confirmar, voltar uma revisão e salvar.

Se alguém mudar a configuração enquanto o seu candidato está aberto, o commit dele é recusado mostrando a diferença, em vez de passar por cima.

# Ler e acompanhar

* Ler interfaces, pools, assinantes, BGP, OSPF, IS-IS, VRRP e bundles.
* Rodar qualquer `show`.
* Receber ao vivo os contadores das interfaces e os totais do CGNAT.

## Desde a 0.149.2

* **lista a tabela de rotas** já separada em campos (VRF, prefixo, próximos saltos, protocolo, distância, métrica, se foi a escolhida), em páginas, com filtro por VRF, família, prefixo e protocolo. Pensada para a tabela cheia: a primeira página chega enquanto o resto ainda está sendo lido, e a lista inteira é uma fotografia só, sem rota repetida nem faltando mesmo que a tabela mude no meio. E dá a contagem por VRF e protocolo;
* diz a **memória** da caixa em números e a **carga de cada worker** do plano de dados — pacotes por chamada e a fração do tempo gasta com pacotes, porque o CPU de um worker que faz polling fica sempre em 100%;
* diz a **velocidade do link** de cada interface, para calcular a utilização em %;
* guarda **24 horas de histórico** dos contadores, uma amostra por minuto, que sobrevive a um reinício da API (um upgrade, por exemplo): o gráfico da interface web não recomeça do zero;
* põe a **revisão** e o **comentário** no aviso de cada commit, para o cliente saber quais commits foram dele;
* responde ao **health check** padrão do gRPC, com o mesmo certificado de cliente;
* diz a quem chama **qual conta ele é e o papel dela** (administrador, operador de CGNAT ou só leitura), sem abrir um candidato.

## As telas do CGNAT, em campos

* quem estava atrás de um endereço público e uma porta, e se a resposta vale para qualquer instante (o pool determinístico, pela fórmula) ou só para agora (um bloco dinâmico ou de reserva, que já foi de outro);
* os assinantes mais perto de esgotar os blocos;
* os descartes;
* a memória e quantas sessões ainda cabem;
* os blocos de cada worker;
* quantas identidades a caixa tem (nunca uma identidade);
* a verificação da trilha de configuração;
* os ALGs ligados em cada pool;
* os encaminhamentos de porta;
* se esta caixa e o par de HA mapeiam os assinantes do mesmo jeito.

Num pool NAT64 o assinante vem como o prefixo IPv6 dele. Cada resposta traz junto a tela da VTY, igual ao que o terminal mostra, porque é a mesma leitura.

## As outras telas, em campos

* o `show ospf interface`: cada interface com a área, o estado, o custo, os vizinhos, o MTU que o OSPF anuncia ao lado do MTU do dataplane, e se os dois travam a adjacência;
* o `show isis interface`: os circuitos, os que estão sem vizinho e se o dataplane está entregando o IS-IS ao sistema;
* o `show hardware`: as placas que o Linux tem, qual leva a rota padrão e o que o dataplane já pegou;
* o `show logging`: a configuração de log de cada daemon de roteamento;
* desde a 0.151.14, o `show log` — o registro do que aconteceu na caixa, com os mesmos filtros —, e o `GetSystem` diz por que o dataplane e o roteamento partiram pela última vez (`boot`, `operator`, `upgrade` ou `unexpected`), para a interface web não precisar adivinhar "reiniciou sozinho";
* desde a 0.152.2, acompanha o registro ao vivo (`WatchEvents`, o `monitor log` da API), configura os destinos syslog do `system` > `logging` e lê, no `GetSystem`, se cada um está chegando.

O `show snmp mib` e o template do Zabbix vêm **como arquivo**, já com o número de empresa da caixa, para importar direto no NMS.

# Testes de rede: ping, traceroute e mtr

O `ping`, o `traceroute` e o `mtr` chegam **linha a linha, enquanto rodam**, cada resposta ou salto já em campos e um resumo no fim. Valem as mesmas regras da VTY: o mesmo endereço, a mesma contagem (até 100), o mesmo limite de 300 segundos, e a caixa recusa com as mesmas palavras. Se quem chamou desistir no meio, a caixa para o teste.

# Ver também

* [SNMP e API de gerência no prismash](/s/wiki/doc/snmp-e-api-de-gerencia-no-prismash-rUPSDMbRvb) — a visão geral
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — papéis, serviços, limites e health check
