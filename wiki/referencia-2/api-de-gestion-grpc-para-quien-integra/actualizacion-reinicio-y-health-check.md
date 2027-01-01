# Actualización, reinicio y health check

Esta página dice lo que ve un cliente de la API cuando el equipo se actualiza o se reinicia, cómo usar el health check y dónde queda el rastro de lo que hizo la API.


:::info
**En pocas palabras:** en una actualización la API queda fuera de servicio cerca de un minuto y toda candidata y todo flujo terminan: reconéctese. El health check es el estándar de gRPC, con un estado por servicio.

:::

# En una actualización y en un reinicio

| Evento | Qué ve el cliente |
|--------|-------------------|
| `system upgrade` (por la VTY o por la API) | El contenedor de gestión se recrea: la API queda fuera de servicio **cerca de un minuto**, y todo flujo, toda candidata abierta y todo proceso de cuenta terminan. Reconéctese y vuelva a abrir |
| `Upgrade` por la API | Un flujo de fases (descarga con progreso, verificación, instalación) que termina **antes** de que la API se reinicie, con cuántos segundos va a quedar fuera. Después, reconéctese y lea `GetVersion`; `GetUpgradeStatus` vuelve a leer la última ejecución, sin importar qué conexión la pidió |
| El historial de 24 horas | Sobrevive a un reinicio de la API y del contenedor (la actualización hace las dos cosas): los gráficos continúan. Un reboot lo vacía, igual que pone en cero los contadores del dataplane |
| `RestartDataplane` | La respuesta llega cuando terminó el reinicio. Mientras el dataplane está fuera, las lecturas que dependen de él responden `UNAVAILABLE` y el health check marca `OperationalService` y `TelemetryService` como `NOT_SERVING` |
| `Reboot`, `Shutdown` | La respuesta llega antes de que el equipo caiga |


:::warning
`RestartDataplane` detiene el reenvío y descarta el bloque de puertos y las sesiones de **todos** los suscriptores, como el `system dataplane restart` en el prompt. Una automatización que lo llama necesita la misma ventana que pediría un operador.

:::

# Health check

Es el `grpc.health.v1` estándar, así que `grpc_health_probe`, el cliente de health de cualquier biblioteca gRPC o un balanceador funcionan sin nada específico. Necesita un certificado de cliente firmado por la CA, aunque no nombre una cuenta.

| Nombre del servicio | `SERVING` cuando | `NOT_SERVING` cuando |
|---------------------|----------------|--------------------|
| `""` (el servidor), `prisma.v1.ConfigService`, `prisma.v1.RouteService`, `prisma.v1.SessionService`, `prisma.v1.SystemService` | El servidor está en servicio | —                  |
| `prisma.v1.OperationalService`, `prisma.v1.TelemetryService` | El dataplane responde a las lecturas de estadísticas | El dataplane no responde (detenido, reiniciándose) |
| `prisma.v1.LogExport` | Todo destino de registros configurado está entregando | Un destino configurado no entrega nada desde hace 60 segundos, teniendo algo que enviar |
| `prisma.v1.Configuration` | La configuración guardada se aplicó entera en el arranque | Parte de ella espera una placa que el equipo no tenía en el arranque (`GetPendingConfiguration` dice cuál) |

Un servicio que el equipo no sirve vuelve `NOT_FOUND`.

El destino de registros detenido tiene nombre propio a propósito. Un colector fuera de servicio no es un equipo que no responde, y un cliente que dejara de llamar a `OperationalService` dejaría de leer justamente el estado que dice qué está mal.

Ejemplo, verificando la exportación de registros:

```
grpc_health_probe -tls -tls-ca-cert ca.crt -tls-client-cert nms.crt \
  -tls-client-key nms.key -tls-server-name prisma-api \
  -addr 192.0.2.10:50051 -service prisma.v1.LogExport
```

# El rastro de lo que hizo la API

* Cada commit queda en el historial de revisiones a nombre de la cuenta del certificado, y en el trail de auditoría con `via api`.
* El registro de eventos del equipo separa quién actuó: `show log source api` lista lo que vino por la API.
* Un commit hecho por la API aparece en el `show running-config` del prompt en el mismo instante, y en el `Subscribe` de todo cliente conectado.

# Ver también

* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — la visión general
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — lo que una actualización le hace al equipo
