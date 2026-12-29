# Servidor físico, paso 4: grabar la ISO e instalar

De la ISO descargada al equipo listo para configurar. Incluye un detalle que atrapa a mucha gente: el equipo necesita reiniciar **dos** veces.

# 1. Descargue y verifique la ISO

Descargue la ISO más nueva en <https://prismarouting.com.br/releases/latest/>, junto con el archivo `.sha256`, y verifique que la descarga llegó entera:

```
sha256sum -c prisma-routing-<versión>.iso.sha256
```

La respuesta tiene que ser `OK`.

# 2. Arranque desde la ISO

Elija una de las dos:

* **Pendrive:** grábela con `dd if=prisma-routing-<versión>.iso of=/dev/sdX bs=4M status=progress oflag=sync`, donde `/dev/sdX` es el pendrive entero (cuidado de no equivocar el disco).
* **IPMI, iDRAC o iLO:** monte la ISO como CD virtual.

# 3. Instale

En el prompt que aparece, escriba `install` y responda las preguntas. En la pregunta sobre la **placa de gestión**, elija el puerto que usará para acceder al equipo, no el del tráfico. Cada pregunta está explicada en [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM).

# 4. Reinicie una vez más

Después del primer arranque desde el disco, reinicie de nuevo:

```
prisma> system reboot
```


:::warning
**¿Por qué dos arranques?** En el primero, el equipo estudia su hardware y calcula el mejor ajuste. Ese ajuste solo vale desde el arranque siguiente. Hasta entonces corre en un modo seguro y más lento, y cualquier prueba de rendimiento hecha en él engaña.

:::

# Cómo saber si salió bien

| Comando | Qué debe ver |
|---------|--------------|
| mensajes del arranque, en la consola | ninguna línea `[FAIL]` |
| `show interface` | los puertos de tráfico en la lista |
| `show system tuning advice` | ningún aviso; si hay uno, dice qué hacer |

Listo. El próximo paso es configurar: [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).
