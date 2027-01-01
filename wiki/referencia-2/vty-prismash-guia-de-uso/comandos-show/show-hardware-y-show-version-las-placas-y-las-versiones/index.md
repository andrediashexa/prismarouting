# show hardware y show version: las placas y las versiones

Esta página explica dos pantallas que usted abre antes que cualquier otra en un equipo nuevo o desconocido: `show hardware`, con las placas de red que tiene el equipo, y `show version`, con las versiones de lo que está instalado y levantado. Forma parte de [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX).


:::info
**En pocas palabras:** `show interface` responde por el dataplane, y en un equipo nuevo viene vacío. `show hardware` responde qué placas físicas ve **Linux**, y marca la que lleva la ruta por defecto (por donde se llega al equipo). `show version` dice las versiones, qué build está usando ahora el dataplane y qué daemons de enrutamiento están corriendo o detenidos.

:::

# Un ejemplo

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

* La primera línea es la versión instalada en disco, y `plugin:` la del dataplane cargado ahora. Aquí las dos son iguales: lo normal.
* `daemons:` lista los que corren y los detenidos. Aquí `isisd` y `ospf6d` están detenidos: una configuración de IS-IS o de OSPFv3 no llegaría a ningún lado.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [show hardware: leer la lista de placas](/s/wiki-es/doc/show-hardware-leer-la-lista-de-placas-uqr4jTLY47) | Las columnas, la MAC, el driver de cada placa y lo que hará el equipo con él, y la línea sobre lo que ya tiene el dataplane |
| [show hardware: la ruta por defecto y las placas que toma el dataplane](/s/wiki-es/doc/show-hardware-la-ruta-por-defecto-y-las-placas-que-toma-el-dataplane-swhV54Zqs5) | Qué placa lleva la ruta por defecto, cuáles va a reclamar el dataplane y qué pasa con la gestión |
| [show version: versiones, build y daemons](/s/wiki-es/doc/show-version-versiones-build-y-daemons-1bjUamifUS) | Qué daemons están levantados, qué build está reenviando de verdad y lo que la pantalla no verifica |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ) — cómo entregar la primera placa al dataplane
