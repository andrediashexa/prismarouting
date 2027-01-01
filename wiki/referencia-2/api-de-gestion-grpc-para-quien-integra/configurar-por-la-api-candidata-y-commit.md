# Configurar por la API: candidata y commit

Esta página muestra cómo un cliente modifica la configuración del equipo por la API, con las mismas reglas del `commit` del prompt.


:::info
**En pocas palabras:** la configuración **viaja como el texto de la VTY**. El cliente abre una **candidata** (una copia de trabajo, como el `configure`), la edita con las líneas que escribiría un operador, la valida y hace commit. Lo que es tipado son las operaciones y las lecturas.

:::

# Cómo viaja la configuración

Una candidata se edita con las líneas que escribe un operador, en una ruta de la jerarquía (por ejemplo `nat` > `cgnat` > `pool P` y la línea `block-size 256`). Se lee de vuelta como el texto que imprime el `show running-config`.

| Llamada | Qué hace la VTY |
|---------|-----------------|
| `OpenCandidate` | `configure` (o a partir de una revisión) |
| `Edit`  | Las líneas, escritas en la ruta dada |
| `ShowCandidate`, `Compare` | El texto de la candidata; `show configuration compare` |
| `Check` | `commit check`. Encontrar un problema no es un error: responder eso es su trabajo |
| `Commit` | `commit`, con `confirmed <minutos>` y `comment <texto>` opcionales, y el reconocimiento de los avisos que la VTY exige confirmar |
| `Confirm` | El `commit` dentro de la ventana del `commit confirmed` |
| `GetPendingConfirm` | La ventana de confirmación que mantiene el equipo: plazo, quién y por qué |
| `Rollback`, `ListRevisions`, `GetRunning` | `rollback <n>` en la candidata; las revisiones; la configuración vigente |
| `Save`  | `save`: lo que el equipo carga en el próximo arranque |
| `GetConfig`, `SetConfig`, `DeleteConfig` | La configuración en campos (interfaces, pools, exportación de registros, rutas estáticas, BGP, OSPF, IS-IS, BFD, sistema, cuentas, PPPoE...). La escritura se convierte en las líneas de la VTY en la candidata y devuelve cuáles fueron |
| `GetSchema` | La gramática entera, tal como la conoce el `?` del prompt, versionada por la versión del equipo y por un digest |
| `ValidateLines` | Líneas verificadas por la VTY en una candidata descartable: cada una aceptada o rechazada con el motivo. No se aplica nada |
| `ListCandidates`, `CloseCandidate` | Las candidatas abiertas de la cuenta, con plazo de expiración; cerrar una |

# Las reglas que el cliente debe respetar

* **Una candidata es una sesión.** Vive en un proceso de la cuenta, como un `configure` en la VTY, hasta que se cierra o pasa **30 minutos** sin uso. Después de eso la llamada vuelve `NOT_FOUND` con el motivo "expirada", y el cliente abre otra. El plazo viene en las respuestas (`idle_seconds`, `expires_at`): léalo, no lo suponga.
* **El commit no le pasa por encima a nadie.** Si la configuración vigente cambió después de que se abrió la candidata (otro cliente, un operador en el prompt), el commit se rechaza con la diferencia y la revisión actual. El cliente abre una candidata nueva y vuelve a aplicar las líneas.
* `**commit**` **aplica;** `**save**` **graba para el arranque**, como en el prompt. `Reboot` y `Shutdown` se rechazan mientras haya algo sin guardar o dentro de una ventana de `commit confirmed`, a menos que el cliente fuerce.
* **La escritura parcial nombra los campos.** En un `SetConfig`, `fields` dice qué cambiar. Vacío significa **todos**, así que un objeto enviado a medias borra lo que no se envió. Nombre los campos.
* **Los secretos nunca se leen.** Contraseñas, claves, comunidades SNMP y secretos de RADIUS vuelven solo como "definido o no". Las líneas devueltas enmascaran el valor, como el `show running-config`.


:::warning
En un `SetConfig` con `fields` vacío, se borra todo lo que usted no envió. Nombre siempre los campos que quiere cambiar.

:::

# Cuando el equipo rechaza

Un rechazo es un status gRPC:

| Status | Cuándo |
|--------|--------|
| `INVALID_ARGUMENT` | Una línea que la VTY rechaza |
| `FAILED_PRECONDITION` | Un commit rechazado o una base que cambió |
| `PERMISSION_DENIED` | Quien no tiene el rol |
| `NOT_FOUND` | Una candidata que no existe |
| `UNAVAILABLE` | El equipo no puede responder |
| `UNAUTHENTICATED` | Un certificado cuyo CN no es una cuenta del equipo, o es el root sin `api permit-root yes` |

El rechazo trae, en los metadatos finales `prisma-diagnostics-bin`, la explicación de la VTY y un **código de motivo** sobre el que el cliente puede decidir: base desactualizada, permiso, candidata expirada, límite de tamaño, uno de los avisos que exigen reconocimiento, gramática, validación, falla al aplicar. La frase de la VTY sigue siendo el mensaje para la persona.

# Próximo paso

* [Límites y compatibilidad del contrato](/s/wiki-es/doc/limites-y-compatibilidad-del-contrato-I9oEcFbkMu)
