# Roles: quién puede llamar a qué

Esta página dice lo que cada rol de cuenta permite hacer por la API.


:::info
**En pocas palabras:** los roles son los de la VTY, sin traducción. La API nunca le da a una cuenta algo que su sesión en la VTY no tendría. Reiniciar y actualizar exigen `operator`, incluso para un administrador.

:::

# Los roles

| Cuenta | Grupo del sistema | Qué puede hacer por la API |
|--------|-------------------|----------------------------|
| `role administrator` | `prisma-admin`    | Todo lo que se configura: enrutamiento, CGNAT, interfaces, cuentas, sistema, PPPoE; los `clear` de interfaz y de enrutamiento; cerrar sesiones PPPoE |
| `role cgnat-operator` | `prisma-cgnat`    | Solo la configuración de CGNAT; cerrar las sesiones de un suscriptor del CGNAT |
| Sin rol | —                 | **Solo lectura**: todas las lecturas, el `Show`, la telemetría, la tabla de rutas, el historial, el `WhoAmI`. No abre candidata: el `configure` se rechaza, como en el prompt |
| `operator` (junto a cualquier rol) | `prisma-operator` | Además del rol: `Reboot`, `Shutdown`, `RestartDataplane` y `Upgrade`. Nada más de lo que es del root |

# Detalles que hacen tropezar

* Un `administrator` **no** reinicia ni actualiza el equipo solo por ser administrador: necesita `operator`.
* Una cuenta de solo lectura de un NOC **puede** tener `operator`.
* Preguntar cuál es la versión más nueva publicada (`Upgrade` con la versión vacía) no cambia nada, y cualquier cuenta puede hacerlo.
* Una llamada sin el rol vuelve `PERMISSION_DENIED`, con el mismo motivo que daría la VTY.

# La primera llamada de un cliente nuevo

`SessionService.WhoAmI` responde, sin abrir nada:

* qué cuenta es el certificado;
* el rol (`administrator`, `cgnat-operator` o `read-only`);
* si configura, configura el CGNAT y opera (`can_operate`).

# Próximo paso

* [Los servicios y las lecturas](/s/wiki-es/doc/los-servicios-y-las-lecturas-YT1WWns5SA)
