# CGNAT 5: el colector IPFIX

Quinto paso de la guía de CGNAT, obligatorio en el modo dinámico: enviar los registros de asignación de puertos a un colector. El **colector IPFIX** es el servidor que recibe y guarda esos registros.

# Por qué es obligatorio en el modo dinámico

En el modo dinámico el equipo decide en el momento qué bloque recibe cada suscriptor. La única prueba de quién tenía qué puerto es el registro exportado.


:::warning
**Sin colector, una orden judicial queda sin respuesta.** Configúrelo antes de poner suscriptores en el pool.

:::

# 9. Configure la exportación

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] logging udp <ip-do-coletor> src 198.51.100.2
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```

* `src` es obligatorio, y `enable` sin destino se rechaza.
* Para no perder registros cuando el colector cae, también existe el transporte TCP (`logging tcp <ip-do-coletor>`, también dentro de `cgnat`).
* Para un colector que solo entiende syslog, use `logging syslog <ip-do-coletor> enterprise <n>`.

[Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) explica la diferencia entre los tres.


:::info
Si lo olvida, el `commit` **no** avisa. Un pool `bpa` sin exportación se acepta en silencio, porque un pool armado antes de que exista el colector es una configuración válida. Quien dice si el equipo está exportando es `show cgnat logging` y el autotest de arranque, que avisa cuando un pool funciona en modo `bpa` y no se está exportando nada.

:::

# ¿Y en el modo determinístico?

Este paso es opcional: la fórmula responde sola, como muestra el paso siguiente. La excepción es un pool determinístico con `reserve`. Los bloques de la reserva quedan fuera de la fórmula y también necesitan el colector.

# Cómo saber si salió bien

`show cgnat logging` dice `state enabled`, y su colector está recibiendo registros.

# Próximo paso

[CGNAT 6: verificar con un suscriptor](/s/wiki-es/doc/cgnat-6-verificar-con-un-suscriptor-IeAcAhK8Hf)
