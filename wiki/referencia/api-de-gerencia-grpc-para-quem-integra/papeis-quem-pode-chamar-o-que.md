# Papéis: quem pode chamar o quê

Esta página diz o que cada papel de conta permite fazer pela API.


:::info
**Em poucas palavras:** os papéis são os da VTY, sem tradução. A API nunca dá a uma conta algo que a sessão dela na VTY não teria. Reiniciar e atualizar exigem `operator`, mesmo para um administrador.

:::

# Os papéis

| Conta | Grupo do sistema | O que pode pela API |
|-------|------------------|---------------------|
| `role administrator` | `prisma-admin`   | Tudo o que se configura: roteamento, CGNAT, interfaces, contas, sistema, PPPoE; os `clear` de interface e de roteamento; encerrar sessões PPPoE |
| `role cgnat-operator` | `prisma-cgnat`   | Só a configuração de CGNAT; encerrar as sessões de um assinante do CGNAT |
| Sem papel | —                | **Só leitura**: todas as leituras, o `Show`, a telemetria, a tabela de rotas, o histórico, o `WhoAmI`. Não abre candidato: o `configure` é recusado, como no prompt |
| `operator` (ao lado de qualquer papel) | `prisma-operator` | Além do papel: `Reboot`, `Shutdown`, `RestartDataplane` e `Upgrade`. Nada mais do que é do root |

# Detalhes que pegam

* Um `administrator` **não** reinicia nem atualiza a caixa só por ser administrador: precisa de `operator`.
* Uma conta só de leitura de um NOC **pode** ter `operator`.
* Perguntar qual é a versão mais nova publicada (`Upgrade` com a versão vazia) não muda nada, e qualquer conta pode.
* Uma chamada sem o papel volta `PERMISSION_DENIED`, com o mesmo motivo que a VTY daria.

# A primeira chamada de um cliente novo

`SessionService.WhoAmI` responde, sem abrir nada:

* qual conta o certificado é;
* o papel (`administrator`, `cgnat-operator` ou `read-only`);
* se ela configura, configura o CGNAT e opera (`can_operate`).

# Próximo passo

* [Os serviços e as leituras](/s/wiki/doc/os-servicos-e-as-leituras-CMaCcvYCPR)
