# Actualizar a mano, sin internet

Esta página trae el mismo proceso del `system upgrade`, hecho a mano, para un equipo que no alcanza internet o para volver de versión.


:::info
**En pocas palabras:** anote la versión, descargue el paquete y el `sha256`, verifíquelo, descomprímalo y ejecute `sudo sh upgrade`. Si la plataforma no coincide, no se escribe nada. Su configuración no se toca (con una excepción en la MTU, al pasar a la 0.152.1).

:::

# Paso a paso

## 1. Anote la versión que está ejecutando

```
prisma> show version
```

Guarde la salida entera en el ticket de cambio. Dice de dónde vino el equipo, y es con ella que usted compara al final.

## 2. Descargue el paquete de la versión nueva

Cada versión está en su propia carpeta en <https://prismarouting.com.br/releases/>, con el paquete y su `sha256` uno al lado del otro. En el propio equipo, reemplazando `<versão>` por el número:

```
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<versão>-upgrade.tar.gz.sha256
```

Solo continúe si la última línea termina en `OK`. Cualquier otra respuesta quiere decir que el archivo que llegó no es el que se publicó. Descárguelo de nuevo y no ejecute el paquete.

Sobre la carpeta de versiones:

* La carpeta `latest/` ofrece siempre el paquete de actualización más nuevo y, a su lado, la ISO más nueva, cada uno con su `sha256`.
* El medio de instalación solo existe para las versiones completas. Una versión que cambia solo el tercer número publica solo el paquete de actualización, y entonces la ISO en `latest/` es la de la última versión completa.
* Eso es lo que quieren decir los números: una versión que cambia solo el tercer número cambia solo lo que lleva el paquete. El kernel, el VPP (el motor del dataplane), el FRR (el enrutamiento) y el propio medio de instalación solo cambian en una versión que cambia el primer o el segundo número.
* La carpeta tiene todas las versiones que todavía saben actualizar un equipo, a partir de la 0.79.0, la primera con el nombre actual. En las versiones de la 0.79.0 a la 0.82.0, el `sha256` se calculó cuando el archivo se copió ahí, porque esas versiones se publicaron sin él.

## 3. Descomprima y ejecute

```
tar xzf prisma-routing-<versão>-upgrade.tar.gz
cd prisma-routing-<versão>-upgrade
sudo sh upgrade
```

El paquete verifica la plataforma del equipo, cambia los archivos del producto y dice, archivo por archivo, qué escribió. Si la plataforma no coincide, se detiene ahí mismo y **no se escribió nada**: el equipo sigue exactamente como estaba antes del comando.

## 4. Guarde

Ejecute `save` antes de cualquier reinicio (vea el aviso en [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF)).

## 5. Elija cuándo reiniciar el dataplane

Vea [Reiniciar el dataplane y leer el show version](/s/wiki-es/doc/reiniciar-el-dataplane-y-leer-el-show-version-7f9LwxfaeT).

# Lo que el paquete toca y lo que no toca


:::info
**La configuración no se toca.** `/etc/prisma-routing/prisma-routing.conf`, las revisiones de rollback y el ajuste de tuning que usted editó siguen donde estaban. El paquete reescribe los archivos del producto, no los suyos.

:::

## La excepción: la MTU, al pasar a la 0.152.1

La **MTU** es el tamaño máximo de paquete que acepta una interfaz. Hasta la 0.152.1, una interfaz sin `mtu` arrancaba en 9000; de ahí en adelante arranca en 1500. Para que el equipo siga como estaba, el paquete hace una vez, al pasar a la 0.152.1 desde una versión anterior:

* escribe `mtu 9000` en toda interfaz de la configuración guardada que no tenía `mtu` (y en las revisiones de rollback, manteniendo sus fechas);
* dice cuáles fueron en la salida, en el bloque `==> interface MTUs`;
* registra en `show log` la línea "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." con la lista;
* deja `/etc/prisma-routing/mtu-9000-kept`: con ese archivo, la placa sigue aceptando tramas de hasta 9000, como antes.

Un `no mtu` suyo después de eso se respeta y no vuelve: la interfaz pasa a 1500.

# Próximo paso

[Reiniciar el dataplane y leer el show version](/s/wiki-es/doc/reiniciar-el-dataplane-y-leer-el-show-version-7f9LwxfaeT)
