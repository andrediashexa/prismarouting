# Comandos show

Esta página le ayuda a encontrar el comando `show` de `prismash` que responde la pregunta que usted tiene en mano. Sirve para quien opera el equipo: a partir de aquí, cada grupo de comandos tiene una página corta, con la salida y cómo leerla.


:::info
**En pocas palabras:** los comandos `show` funcionan en el modo operativo **y** en el de configuración, en cualquier nivel. Cualquier `show` acepta filtros después de `|`. Empiece por la tabla "Qué mirar primero" y siga a la página del comando.

:::

# Un ejemplo

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

* `Admin` es lo que alguien configuró; `Link` es lo que está haciendo el cable.
* `enp1s0` está up/up: normal.
* `enp2s0` está up/down: la configuración está levantada, y el problema es el cable, el transceptor o el otro lado. La última línea se lo dice.

# Qué mirar primero

| Síntoma | Comando |
|---------|---------|
| "suscriptor sin internet" | `show cgnat subscriber <ip-interna>` |
| "se pierden paquetes" | `show cgnat drops` |
| "la ruta está ahí y el tráfico no pasa" | `show route verbose` |
| "¿de quién era esta IP:puerto?" | `show cgnat translation <ip> <puerto>` |
| "¿se va a llenar el pool?" | `show cgnat top` |
| "¿el colector está recibiendo?" | `show cgnat logging` |
| "¿qué cambió aquí?" | `show cgnat history` |
| "¿qué estoy a punto de aplicar?" | `show configuration compare` |
| "¿este puerto cayó o alguien hizo shutdown?" | `show interface terse` |
| "¿para qué sirve este puerto?" | `show interface description` |
| "el dataplane no tiene ninguna interfaz" | `show hardware` |
| "¿el enlace está lleno?" | `show interface utilization <nombre>` |
| "¿cuánta luz está llegando? ¿errores de CRC?" | `show interface <nombre> transceiver` |
| "¿se cayó la sesión BFD?" | `show bfd peers` |
| "¿qué pasó en este equipo?" | `show log` |

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [show cgnat: las preguntas del CGNAT](/s/wiki-es/doc/show-cgnat-las-preguntas-del-cgnat-LA41z4ngE8) | Todo sobre un suscriptor, los descartes, los pools, los ALG y los reenvíos de puerto |
| [show cgnat translation: de quién era la IP y el puerto](/s/wiki-es/doc/show-cgnat-translation-de-quien-era-la-ip-y-el-puerto-HC3bgH6kcY) | Quién estaba detrás de una IP pública y un puerto, ahora o en un instante pasado, y cuánto vale la respuesta como prueba |
| [show route: la tabla que reenvía](/s/wiki-es/doc/show-route-la-tabla-que-reenvia-v36RQy6civ) | Lo que el equipo realmente hace con un paquete, y dónde el dataplane y el enrutamiento no coinciden |
| [show this y show configuration: lo que está configurado](/s/wiki-es/doc/show-this-y-show-configuration-lo-que-esta-configurado-SYBdlaKz57) | La configuración del nivel en el que usted está, y lo que el equipo verificó o solo transmitió |
| [show bgp, ospf e isis: la adyacencia y lo que llegó a reenviarse](/s/wiki-es/doc/show-bgp-ospf-e-isis-la-adyacencia-y-lo-que-llego-a-reenviarse-qxq0644ARW) | Las sesiones de enrutamiento y cuántos de sus prefijos están en la tabla que reenvía |
| [show mpls: LDP, etiquetas y RSVP-TE](/s/wiki-es/doc/show-mpls-ldp-etiquetas-y-rsvp-te-fHTM0G6gYa) | Si MPLS está levantado, las etiquetas y los caminos RSVP-TE |
| [show flowspec: las reglas FlowSpec](/s/wiki-es/doc/show-flowspec-las-reglas-flowspec-gslyD5rO2S) | Las reglas que enviaron los vecinos y lo que hizo el equipo con cada una |
| [Filtrar y paginar la salida de un show](/s/wiki-es/doc/filtrar-y-paginar-la-salida-de-un-show-fJxxFh8dVk) | Cómo filtrar con la barra vertical y cómo moverse en una salida más grande que la pantalla |
| [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) | Los puertos, los contadores, la MTU, las VRF y los roles de cada interfaz |
| [show hardware y show version: las placas y las versiones](/s/wiki-es/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g) | Las placas, lo que reconoce el kernel, las versiones y los daemons levantados |
| [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) | El resto de los `show` del modo operativo |
| [show log: qué pasó en el equipo](/s/wiki-es/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) | El registro de eventos, los tipos y cómo filtrar |

# Ver también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — estos comandos aplicados a un problema real
* [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — lo que responde por el pasado
