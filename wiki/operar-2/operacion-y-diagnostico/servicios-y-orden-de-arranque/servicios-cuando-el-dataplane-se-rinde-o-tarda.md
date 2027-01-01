# Servicios: cuando el dataplane se rinde o tarda

Esta página explica qué hace el equipo cuando el dataplane no arranca, y por qué el arranque espera al dataplane antes de aplicar la configuración.

# Cuando el dataplane se rindió

El dataplane en contenedor intenta arrancar cinco veces. Después de eso, Docker se rinde. Cada 5 segundos, el vigilante verifica. Si encuentra el dataplane detenido:


1. **anota por qué** en `/var/log/prisma-routing/why-the-dataplane-stopped`: el estado del contenedor, el código de salida y las últimas ochenta líneas que escribió el dataplane;
2. solo entonces devuelve la placa al kernel, una vez por arranque.

El mismo vigilante se ocupa de dos casos antes de ese:

* un dataplane que se cayó y que Docker levantó de nuevo vuelve sin ninguna configuración; el vigilante le pone la configuración vigente, algunos segundos después;
* un dataplane que salió solo con status 0, sin que nadie lo mandara (Docker no reinicia ese), se inicia de nuevo, hasta cinco veces por arranque.


:::warning
**Lea el archivo del motivo antes de reiniciar.** Reiniciar el equipo borra el log del contenedor, y el archivo existe justamente porque reiniciar es lo primero que hace cualquiera. Cuando el archivo existe, la VTY y el autotest apuntan a él en lugar de mandar a consultar el log del contenedor, que en ese equipo está vacío.

:::

El paso a paso del diagnóstico está en [El equipo arrancó y no reenvía](/s/wiki-es/doc/el-equipo-arranco-y-no-reenvia-DtycFpWiAw).

# La espera antes de aplicar la configuración

`prisma-routing.service` espera a que el dataplane **acepte comandos** antes de aplicar la configuración. El motivo:

* el contenedor se crea antes de que el VPP dentro de él esté sirviendo;
* en las units, systemd considera iniciado el `vpp.service` apenas arranca el proceso.

En los dos casos, el socket de la CLI y los plugins tardan un poco más, y aplicar antes de eso falla de forma intermitente.

Esa espera **se explica en la consola**, que es donde está la persona:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

| Resultado | Qué dice la consola |
|-----------|---------------------|
| espera lo bastante corta para que nadie la note | nada                |
| espera que termina normalmente | ningún aviso        |
| se agota el tiempo | lo que costó: *la configuración de CGNAT NO se aplicó* |


:::info
**El límite de 60 segundos es generoso a propósito.** El VPP responde en 5 a 21 segundos en una VM sin hugepages y con un worker, y un equipo con 32 GB de hugepages y dieciséis workers tarda más.

:::

# Próximo paso

[Servicios: volver a las units sin contenedores](/s/wiki-es/doc/servicios-volver-a-las-units-sin-contenedores-atPOWk0MfV)
