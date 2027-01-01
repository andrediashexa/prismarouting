# Hardware: módulo SFP+ no homologado y anillo de la placa

Esta página muestra dos ajustes de hardware en `system` > `hardware`: aceptar un módulo SFP+ de terceros en una placa Intel ixgbe, y aumentar el anillo de recepción o transmisión de la placa. Los dos valen solo a partir del próximo arranque.


:::info
**En pocas palabras:** `unsupported-sfp allow` hace que la placa ixgbe acepte un módulo que Intel no homologó. `rx-ring` y `tx-ring` aumentan el anillo de la placa cuando `rx-miss` o `tx-error` crecen sin que el enlace esté saturado. Ejecute `save` antes de reiniciar.

:::

# Módulo SFP+ no homologado en una placa ixgbe

El driver `ixgbe` (Intel X520, X540, X550 y familia) rechaza la placa entera cuando el módulo SFP+ no está en su lista. La placa desaparece de Linux y no llega al dataplane, y el journal del arranque dice:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

Con un módulo de terceros, que es común, o con un módulo que a veces se lee mal, active la aceptación:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

* Vale a partir del próximo arranque: el equipo pone `ixgbe.allow_unsupported_sfp=1` en la línea de comandos del kernel, que el driver lee cuando carga.
* `show system hardware` muestra lo que está configurado y lo que tiene el arranque actual.
* Intel avisa que un módulo que no probó puede ser inestable; por eso viene desactivado. `no unsupported-sfp` vuelve al valor por defecto, que lo rechaza.

# El anillo de la placa: `rx-ring` y `tx-ring`

Cada cola de cada placa tiene un anillo de recepción y uno de transmisión, medidos en **descriptores**: cuántos paquetes guarda la placa mientras el dataplane no los busca (RX) o mientras ella no logra enviarlos (TX). Piense en una fila de espera: un anillo más grande aguanta más gente que llega de una vez.

El valor por defecto del driver es 1024. Un anillo más grande absorbe ráfagas cortas a costa de un poco de memoria. Es lo primero que se intenta cuando el `rx-miss` o el `tx-error` de `show interface` crecen sin que el enlace esté saturado.

## Ejemplo

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

## Qué acepta cada placa

Un número que la placa instalada no acepta se rechaza en el momento, diciendo lo que acepta:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Placa | Qué acepta el anillo |
|-------|----------------------|
| Intel X520, X540, X550 y familia (`ixgbe`) | de 64 a 8192, múltiplo de 8 |
| Intel X710, XL710 y familia (`i40e`) | de 64 a 8160, múltiplo de 32 |
| Mellanox ConnectX (`mlx5`) | potencia de 2, de 64 hasta el máximo que informa el firmware de la placa |

* Con más de una placa entregada al dataplane, el número vale para todas, y el equipo aplica el límite de la más restrictiva.
* Una placa que la tabla no conoce se trata con lo que aceptan todas las familias, una potencia de 2 de 64 a 4096, y la pantalla dice que no la conoce.

## Cuándo empieza a valer

El anillo se lee cuando arranca el dataplane, así que vale a partir del próximo arranque: el `commit` graba el número y **no reinicia nada**.


:::warning
**Solo vale si el archivo se guarda.** El arranque vuelve a aplicar el archivo guardado, y un archivo que no tiene el anillo lo deshace. Ejecute `save` antes de reiniciar; el `commit` avisa cuando falta.

Reiniciar el dataplane detiene el reenvío y descarta el bloque de puertos y las sesiones de **todos** los suscriptores. Hágalo en una ventana de mantenimiento.

:::

# Cómo saber si salió bien

`show system hardware` dice qué placas tomó el dataplane, qué acepta cada una y qué está configurado:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

Para saber si el anillo más grande ayudó, compare la **tasa** del `tx-error` (cuánto subió, dividido por los paquetes enviados en el mismo intervalo) antes y después, en el mismo horario de tráfico. El contador solo crece y por sí solo no dice nada.

# Próximo paso

* [Enviar el registro de eventos a un syslog](/s/wiki-es/doc/enviar-el-registro-de-eventos-a-un-syslog-BwpWQnhbOs)
