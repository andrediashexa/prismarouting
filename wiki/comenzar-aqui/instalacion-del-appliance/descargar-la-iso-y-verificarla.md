# Descargar la ISO y verificarla

Esta página indica dónde descargar la ISO, qué archivo usar para una máquina nueva y cuál usar para actualizar un equipo ya instalado.

# ISO o paquete de actualización

La ISO está en <https://prismarouting.com.br/releases/>, en la carpeta de la versión, con el `sha256` al lado. No toda versión trae ISO: las que solo traen el paquete de actualización son correcciones que se aplican sobre un equipo ya instalado.

Por eso la carpeta <https://prismarouting.com.br/releases/latest/> ofrece **dos** cosas, cada una con su `sha256`:

| Archivo | Para qué |
|---------|----------|
| La **ISO más nueva** (`prisma-routing-<versión>.iso`) | Es la que se graba para una máquina nueva |
| El **paquete de actualización más nuevo** (`prisma-routing-<versión>-upgrade.tar.gz`) | Es el que se aplica después |

Después de una versión solo de corrección, los dos tienen números distintos, y eso es lo esperado. La ISO es de la última versión completa y el paquete es de la corrección más reciente.

# Para una máquina nueva


1. Descargue la ISO de `latest/`.
2. Verifíquela antes de grabarla: `sha256sum -c prisma-routing-<versión>.iso.sha256` tiene que responder `OK`.
3. Grábela e instale.

# Después de instalado

Lleve el equipo a la versión más nueva desde la propia VTY:

```
prisma> system upgrade
prisma> system upgrade <versão>
```

* Sin versión, solo indica qué versión ejecuta el equipo y cuál es la más nueva publicada.
* Con versión, descarga el paquete del directorio público, rechaza el paquete si no coincide con el `sha256` y lo aplica.

El resto, incluido el `save` antes del próximo reinicio, está en [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF).

# Próximo paso

[El comando install y la elección del disco](/s/wiki-es/doc/el-comando-install-y-la-eleccion-del-disco-LckAaeHwQC)
