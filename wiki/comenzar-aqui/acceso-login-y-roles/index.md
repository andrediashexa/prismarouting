# Acceso, login y roles

Esta página indica dónde cae una cuenta cuando entra al equipo, por consola o SSH, y qué puede cambiar cada rol. Es para quien va a crear las cuentas de operador y necesita saber qué alcanza cada una.


:::info
**En pocas palabras:** todo login cae en `prismash`, la VTY del equipo. Lo que cada cuenta puede cambiar viene de los grupos del sistema: `prisma-admin` cambia todo, `prisma-cgnat` solo el CGNAT, y sin grupo la cuenta solo lee. Reiniciar y actualizar requieren `root` u `operator`.

:::

# Dónde cae usted al entrar

| Situación | Qué ocurre |
|-----------|------------|
| Login por consola o SSH | Cae en `prismash` |
| `start shell` dentro de la VTY | Solo `root` y `prisma-admin`: abre un shell en el sistema. `exit` vuelve a la VTY |
| `ssh <conta>@<caixa> "<comando>"`, `scp`, `rsync` | `root` y `prisma-admin` llegan a un shell real. **Cualquier otra cuenta** tiene el comando ejecutado por la VTY, como un `prismash -c`, con su rol. `scp` y `rsync` no funcionan para ella |
| `prismash` falla al iniciar | `root` y `prisma-admin` caen en un shell **con el motivo impreso**. Cualquier otra cuenta ve el motivo y la sesión termina |
| Arranque con `prismash=off` | Omite la VTY por completo, para `root` y `prisma-admin`. La ISO ofrece esto como entrada de menú |

## Consola de la ISO y consola del equipo instalado

* En la **ISO** la consola tiene autologin: la cuenta root está bloqueada, no hay nada que autenticar.
* En la máquina **instalada** no hay autologin, y la contraseña es la definida durante la instalación.

El autologin de consola lo hace **solo la ISO**, y el instalador lo elimina del destino. En una máquina instalada significaría que el acceso físico o por IPMI equivale a acceso total sin contraseña. Eso es una decisión del operador, no un valor predeterminado del producto.

# Guía

| Página | Qué responde |
|--------|--------------|
| [start shell y la salida de emergencia](/s/wiki-es/doc/start-shell-y-la-salida-de-emergencia-vpnao8evWC) | Quién abre un shell, y cómo entrar si la VTY no inicia |
| [La VTY en el plano de gestión](/s/wiki-es/doc/la-vty-en-el-plano-de-gestion-af64agRjZt) | Por qué la VTY se ejecuta en un contenedor, y qué cambia eso para usted |
| [Roles y permisos](/s/wiki-es/doc/roles-y-permisos-0hkNhbdbzA) | Los grupos del sistema y lo que exige cada cambio |
| [El operador: reinicio y actualización sin root](/s/wiki-es/doc/el-operador-reinicio-y-actualizacion-sin-root-qm7mnDdg6V) | Cómo dejar que una cuenta reinicie y actualice el equipo |
| [Una cuenta común necesita alcanzar el dataplane](/s/wiki-es/doc/una-cuenta-comun-necesita-alcanzar-el-dataplane-2VD0kp5uck) | Cómo crear la primera cuenta y verificar que su rol funciona |
| [Usar prismash en scripts](/s/wiki-es/doc/usar-prismash-en-scripts-ARTyjCZnAK) | `prismash -c`, `--load`, el lote que entra completo o no entra, y las rutas |

# Ver también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): la secuencia completa de configuración
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3): cómo crear cuentas y ajustar el SSH
