# Los demás comandos show

Esta página reúne los comandos `show` que no tienen página propia, separados por tema. Úsela como referencia rápida para encontrar el comando correcto. Forma parte de [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX).


:::info
**En pocas palabras:** la lista está dividida en tres páginas por tema (configuración e interfaces; sistema y versiones; enrutamiento, PPPoE e integraciones). Tres comandos con una salida más rica tienen página propia: `show system load`, `show traffic by-set` y `capture`. Lo que no responde el propio equipo se transmite al `vtysh` de FRR, así que la sintaxis completa de FRR vale después de la primera palabra.

:::

# Un ejemplo

```
prisma> show configuration compare
```

Muestra las diferencias de la candidata (lo que usted escribió y todavía no aplicó) contra la configuración vigente, o `no differences`. Es el comando para "¿qué estoy a punto de aplicar?".

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [Los demás show: configuración e interfaces](/s/wiki-es/doc/los-demas-show-configuracion-e-interfaces-wepwArUfG7) | La configuración candidata y vigente, rollback, interfaces, placas, LACP y túneles |
| [Los demás show: sistema y versiones](/s/wiki-es/doc/los-demas-show-sistema-y-versiones-DhdtA65wfX) | CPU, memoria, ajustes de las placas, gestión, carga, tuning, logging, uptime, versión y licencia |
| [Los demás show: enrutamiento, PPPoE e integraciones](/s/wiki-es/doc/los-demas-show-enrutamiento-pppoe-e-integraciones-6BUYb9Gdqf) | Rutas, BGP, OSPF, IS-IS, BFD, políticas, NAT64, PPPoE, RADIUS, SNMP y el registro de eventos |
| [show system load: cuánto falta para el límite](/s/wiki-es/doc/show-system-load-cuanto-falta-para-el-limite-BpX7r5SOAs) | Qué tan cargado está el reenvío, por worker, y cuánto puede llevar todavía |
| [show traffic by-set: el tráfico por contenido](/s/wiki-es/doc/show-traffic-by-set-el-trafico-por-contenido-b8ijhrQ7Ys) | Cuánto del tráfico es de cada conjunto de prefijos (YouTube, Netflix…) |
| [capture: los paquetes de un suscriptor](/s/wiki-es/doc/capture-los-paquetes-de-un-suscriptor-WPWVhwhRcq) | Cómo capturar el tráfico de un suscriptor durante algunos segundos y leer el resumen por puerto |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
