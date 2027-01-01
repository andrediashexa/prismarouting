# Recusas de acesso: SSH e contas

Estas duas recusas protegem você de se trancar fora da caixa. Nas duas, nada é aplicado.

# `this change locks everybody out`

**O que quer dizer:** depois dessa mudança nenhuma conta entraria por SSH. Ou nenhuma tem chave autorizada, ou a autenticação por senha ficaria desligada para todas as que têm senha.

**O que fazer:** dê uma chave a alguma conta, ou volte a permitir senha para uma que tenha.

# `this change leaves nobody able to configure the box`

**O que quer dizer:** alguém ainda entra, mas ninguém que entre tem o papel de administrador. Um operador de CGNAT não concede papel, então a volta seria por um shell de root que talvez ninguém tenha.

**O que fazer:** dê `role administrator` a outra conta antes, ou permita o root por SSH.

O console não conta como saída: ele pode não estar ao alcance de quem está configurando. Os comandos de SSH e de contas estão em [Sistema, SSH, hostname, DNS e contas de usuário](/s/wiki/doc/sistema-ssh-hostname-dns-e-contas-de-usuario-GEgsKRdB1d).

# Ver também

* [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) — todas as mensagens
