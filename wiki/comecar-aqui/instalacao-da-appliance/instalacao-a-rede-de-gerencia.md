# Instalação: a rede de gerência

Como a instalação configura a rede de gerência, e o que ela avisa de uma mídia antiga. Esta página faz parte de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

## Rede de gerência

**Uma appliance que não pode ser alcançada depois de reiniciar não é uma appliance.** O instalador pergunta, junto com as outras perguntas e antes de qualquer escrita, **em qual placa** a caixa é gerenciada e **como ela é endereçada**:

```
  A NEW BOX IS CONFIGURED AT ITS CONSOLE, and that is the default
  here: every card this machine has goes to the dataplane, and none
  of them is kept back to be managed on. Answer with a card only if
  this box is reached over the network after it reboots; that card
  is then the one card the dataplane will not claim.

Network cards on this machine:
  a) enp1s0     up     virtio_net   192.0.2.10/24   <- this medium is reaching the network on this one
  b) enp2s0     down   virtio_net   none
  none) no management network   (this box is reached at its console)   <- default

Which card is this box managed on (letter, or a name) [none]:
```

A lista usa o nome que o Linux dá à placa (`enp1s0`, `enp2s0`), que é também o nome com que ela aparece na VTY depois: a caixa instalada mantém o nome do Linux para cada placa, inclusive as que o dataplane reivindica. A lista mostra **o que cada placa é** - se está no ar, qual driver a move, qual endereço ela está carregando neste minuto - porque `enp1s0` e `enp2s0` não dizem a ninguém qual cabo está em qual. A placa pela qual a própria mídia está alcançando a rede agora é apontada na lista, porque é a que o operador quer quando quer uma: ela não é mais o padrão.


:::info
**O padrão é** `**none**`**.** Desde a 0.76.0 a caixa reivindica sozinha todas as placas que tem, e uma caixa nova é configurada no console dela. Responder uma placa é uma decisão: aquela placa passa a ser a única que o dataplane **não** vai reivindicar. Quem aperta Enter recebe a caixa que este produto descreve, em vez de uma placa guardada de lado sem ninguém ter decidido isso.

Antes desta versão o padrão era a placa da própria mídia, e uma instalação não assistida tomava essa placa sem nada dito - com ninguém olhando, que é justamente quando a decisão não devia ser tomada sozinha.

:::

Ao responder uma placa, o instalador pergunta em seguida como ela é endereçada:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**O padrão do endereço é** `**dhcp**`**.** Uma máquina virtual em rede de laboratório tem servidor DHCP e nenhum endereço reservado; uma appliance no rack tem endereço reservado e muitas vezes nenhum DHCP. Só um dos dois pode ser o padrão, e é o primeiro: quem aperta Enter precisa receber uma caixa que funciona. Quem está montando o rack já tem o endereço anotado na frente e digita - é uma resposta nos dois casos.

O preço está dito: uma caixa que responde `dhcp` onde ninguém responde espera o cliente desistir antes de terminar o boot, e depois **diz no console** que está sem endereço.

:::

Com endereço estático, o instalador ainda pergunta o gateway e os servidores DNS. **Um gateway fora da sub-rede do endereço é recusado na hora**, por aritmética: o `ifup` recusa essa rota quando a interface sobe e segue em frente, então a caixa subiria com endereço, sem rota padrão, alcançável a partir da própria sub-rede e de mais lugar nenhum. De longe isso é indistinguível de uma caixa que não bootou.

`none` também é resposta, e é **gravada**. Sem o arquivo, uma caixa cujo operador escolheu não ter rede de gerência e uma caixa instalada por uma mídia que nunca perguntou são a mesma caixa no disco - e uma das duas precisa ser gritada em todo boot enquanto a outra não.


:::warning
**Responder** `**none**` **decide também quem fica com as placas.** A reserva que impede o dataplane de tomar uma placa **é** esta resposta: sem ela, nada está reservado para o Linux, e placa que nada reserva é placa que o dataplane reivindica no próximo boot — todas elas, inclusive a que você está usando para administrar a caixa.

A caixa não se perde: o endereço passa para o par que o dataplane mantém para aquela placa, e ela passa a ser alcançada **através** do dataplane em vez de ao lado dele. Mas é uma mudança de caminho que ninguém pediu, e o autoteste avisa em todo boot enquanto isso for verdade:

```
no management network was asked for, and this box is on one anyway
```

Para guardar uma placa para o Linux depois, escreva a estrofe que o instalador teria escrito — num shell de administrador (`start shell`) — e reinicie a caixa:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

Endereço estático leva `inet static` e uma linha `address`. O outro caminho, sem shell, é nomear na VTY a placa dos assinantes em `system` > `dataplane` > `interface <placa>`: o dataplane passa a reivindicar só ela, e as demais ficam com o Linux. Ver [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

### O que a caixa diz depois

O autoteste de boot lê **o mesmo arquivo** de volta em todo boot e conta o que aconteceu com ele:

| Linha no autoteste | Significado |
|--------------------|-------------|
| `[ ok ] managed on enp1s0 (dhcp)` | com o endereço e a rota impressos embaixo |
| `[warn] enp1s0 is up with no default route` | tem endereço, não tem rota padrão, e nenhum gateway foi pedido |
| `[FAIL] ... has an address and no default route` | **o gateway respondido não valeu.** A linha nomeia o gateway que não entrou |
| `[FAIL] ... has no address` | DHCP sem resposta, ou o `ifup` falhou |
| `[FAIL] management network: this box has no card called enp1s0` | a placa da instalação não está mais na caixa. Lista as que estão |
| `[FAIL] no management network: nothing was ever written for one` | mídia até a 0.72.0. A linha traz os comandos que resolvem a partir daquele console |
| `[info] no management network was asked for at install time` | respondeu `none`, e a caixa está mesmo só no console |
| `[warn] no management network was asked for, and this box is on one anyway` | respondeu `none`, mas o Linux tem placa com endereço — e é placa que o dataplane reivindica no próximo boot |


:::success
**O endereço é impresso em todo boot**, e é metade do motivo de o DHCP poder ser o padrão: uma caixa cujo endereço ninguém escolheu ainda diz, para quem está de pé na frente do console serial, para onde dar `ssh`.

:::

## Mídia antiga traz chave de SSH, e a instalação avisa

Mídias antigas deste produto vinham com as chaves de host do SSH já prontas dentro da imagem. Toda caixa instalada de uma dessas mídias respondia com a mesma chave, e a metade privada dela está na própria mídia.

Essas chaves não vão para o disco: a instalação apaga o que veio na mídia e gera um par novo, desta caixa. Quando a mídia carrega chaves, ela diz isso no console:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```


:::warning
**A caixa recém-instalada está limpa; o aviso é sobre a mídia.** As outras caixas que foram instaladas dessa mesma mídia continuam respondendo com aquela chave até alguém gerar chaves novas em cada uma. O procedimento, e o que ele custa a quem administra, estão em [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt), na seção sobre o autoteste dizer que as chaves SSH não foram geradas na caixa.

:::

Mídia nova não carrega chave nenhuma, e nesse caso a instalação não diz nada disso.

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) — a página que reúne este assunto
