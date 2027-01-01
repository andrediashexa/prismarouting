# Límites y compatibilidad del contrato

Esta página reúne los límites con los que se encuentra un cliente de la API y explica cómo evoluciona el contrato entre versiones.


:::info
**En pocas palabras:** las llamadas sin respuesta caen a los 300 segundos, las candidatas inactivas a los 30 minutos, y cada proceso de la cuenta hace una llamada a la vez. El contrato `prisma.v1` solo crece: un cliente antiguo sigue funcionando en un equipo nuevo.

:::

# Límites

| Límite | Valor | Qué hacer |
|--------|-------|-----------|
| Una llamada sin respuesta | 300 segundos | Vuelve `UNAVAILABLE`; la llamada siguiente se atiende |
| Candidata inactiva | 30 minutos | Abrir otra |
| Una llamada a la vez en cada proceso de la cuenta | Cada candidata, las lecturas, el `Show` y las rutas tienen procesos separados | Un `ping` largo no retrasa una lectura de estado; dos `Show` de la misma cuenta corren uno después del otro |
| `commit confirmed` | 1 a 60 minutos | Fuera de eso, la llamada se rechaza |
| La revisión en un evento | Leída como la cuenta que se suscribe al flujo | Una cuenta que ve menos de la configuración (una de solo lectura no ve los pools) lee otro identificador para la misma configuración |

# Cómo evoluciona el contrato

El contrato solo crece dentro de `prisma.v1`:

* los campos, llamadas y valores **solo se agregan**, con números nunca usados antes;
* nada se renumera ni se reutiliza;
* un cliente hecho para una versión más antigua sigue funcionando en un equipo más nuevo y simplemente no ve lo que no conoce;
* un cambio incompatible sería un paquete `prisma.v2`, servido junto al `v1`.


:::info
El contrato (el archivo `.proto` del paquete `prisma.v1`, más el `grpc.health.v1` estándar) no se publica en esta wiki: pídalo junto con la versión que corren sus equipos. El servidor no ofrece reflexión de gRPC, así que herramientas como `grpcurl` necesitan el archivo. La gramática de la configuración, en cambio, la responde el propio equipo por `GetSchema`.

:::

# Próximo paso

* [Actualización, reinicio y health check](/s/wiki-es/doc/actualizacion-reinicio-y-health-check-HOUDFLNh4v)
