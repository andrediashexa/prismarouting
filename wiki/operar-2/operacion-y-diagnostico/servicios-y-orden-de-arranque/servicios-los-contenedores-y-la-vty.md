# Servicios: los contenedores y la VTY

Esta página explica dónde corre la VTY, qué puede hacer en el host y qué prepara el equipo antes de levantar los contenedores.

# La VTY corre en el contenedor de gestión

La VTY corre en `prisma-routing_mgmt_1`. El login entra en ella con el propio usuario y los propios grupos, así que el rol de cada cuenta es el mismo de antes.

El contenedor solo tiene una red interna propia, que alcanza el host y nada más. Lee del host, en modo solo lectura, lo que la VTY necesita saber del equipo: las placas, las rutas, los núcleos, si el equipo está en el medio de instalación.

# Lo que actúa en el host pasa por el host

| Comando | Dónde corre |
|---------|-------------|
| `ping`, `traceroute`, `mtr` | salen por la red del host |
| `install`, `system upgrade`, `system dataplane restart` | corren en la VTY del host, en la misma terminal. Para una cuenta con `operator` que no es root, la actualización y el reinicio del dataplane corren en el host como una unidad propia, y la VTY muestra lo que esta escribe |
| `start shell` | abre un shell en el host, solo para `root` y para cuentas con el rol `administrator`. Cualquier otra cuenta recibe el rechazo, y un comando que pase por `ssh` lo ejecuta la VTY, con su rol, y no un shell |


:::info
**Nadie queda bloqueado afuera.** Si el contenedor no está en marcha, la VTY corre en el host. Para devolver la VTY al host en un equipo: `touch /etc/prisma-routing/vty-on-host`.

:::

# Qué hace la unit antes de levantar los contenedores

Cada una de estas etapas existe porque un equipo que se la saltó arrancó mal:


1. **Carga las imágenes** que trajo el medio de instalación (`/usr/lib/prisma-routing/images.tar.gz`) y escribe la tag encontrada donde la lee el compose. Sin eso, el equipo pediría una imagen a un registry, y un appliance no tiene ruta hacia ninguno.
2. **Escribe el nodo de dispositivo de la placa** que este arranque vinculó, porque cuál nodo es depende del driver que el equipo logró usar.
3. Después de arrancar, **entrega el segmento de la API binaria al grupo** `**vpp**`. Es lo que permite que una cuenta de operador configure el equipo.

# Dos decisiones que conviene entender

* **Ninguna unit "arrastra" un dataplane.** `Requires=` y `Wants=` *inician* lo que nombran: en un equipo con contenedores, eso levantaría un segundo dataplane junto al que está corriendo. Lo que existe es `After=`, que solo ordena.
* **No existe un** `**ExecStop**` **que borre la configuración.** La configuración vive en el VPP. Detener el servicio **no** borra pools de producción: quitar un pool es una acción del operador, por la VTY.

# Próximo paso

[Servicios: cuando el dataplane se rinde o tarda](/s/wiki-es/doc/servicios-cuando-el-dataplane-se-rinde-o-tarda-jEFAaaLR5K)
