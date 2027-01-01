# show interface: las interfaces del dataplane

Esta página muestra lo que dice `show interface` de cada puerto del dataplane y cómo leerlo. Es el primer comando para saber si un puerto está levantado, con qué dirección y con qué nombre lo ve el enrutamiento. Forma parte de [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX).


:::info
**En pocas palabras:** `show interface` responde por el **dataplane** (la parte que reenvía los paquetes), con estado, MTU, direcciones y el nombre en Linux. Con el nombre de una interfaz, trae su informe, con los contadores. Cada lectura especializada (`terse`, `description`, `utilization`, `drops`, `transceiver`) tiene página propia.

:::

# Ejemplo

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

# Cómo leerlo

| Columna | Qué significa |
|---------|---------------|
| `Interface` | El nombre de la interfaz en el dataplane |
| `State` | Si está levantada |
| `MTU`   | El tamaño máximo de paquete |
| `Address` | Las direcciones; `-` cuando no tiene |
| `Linux` | El nombre del par en Linux, que es el nombre que usan FRR e `ip`; `-` es una interfaz sin par |

* La columna `Linux` está al lado porque quien pasa de `prismash` a las herramientas de Linux necesita los dos nombres lado a lado.
* **El número al final de la lista** es el de interfaces que reenvían. Es el número que hay que comparar con las placas que usted instaló.
* La visión de FRR sigue en `show ip interface`.

Para el informe de una sola interfaz (`show interface <nombre>`), vea [Interfaz: cómo verificar](/s/wiki-es/doc/interfaz-como-verificar-Z8Dd7hSU4N).

## El nombre de cada placa

**La placa aparece con el nombre que le daba Linux.** El equipo reclama las placas solo y bautiza cada una, en el dataplane, con el nombre que tenía en Linux: la `enp1s0` sigue siendo `enp1s0`, y así aparece aquí, en el prompt y en el enrutamiento.

* Una placa con bloque `interface` entra en Linux con ese mismo nombre, y es el que muestra la columna **Linux**. `linux-name` solo hace falta para elegir otro.
* Un puerto cuyo nombre tiene barras es una placa que nadie nombró. El enrutamiento rechaza nombres de más de 16 caracteres, y el `commit` lo dice antes de intentarlo.


:::warning
Este comando antes se transmitía a `vtysh`, que ve solo lo que reflejó `linux_cp`. En un equipo con una `GigabitEthernet0/12/0` configurada, la respuesta era `lo`: la lista sin las interfaces que llevan el tráfico.

Es la misma trampa que `show ip route`: la pregunta respondida por el lado equivocado.

:::

## Lo que entra en la lista

**La lista es de lo que usted configuró:** placas, subinterfaces de VLAN y loopbacks.

* `local0` no aparece: es la interfaz nula de VPP y no configura nada.
* El `tap` del par `linux_cp` tampoco: lo crea y lo destruye este producto. Su nombre también salió de la columna **Linux**, que trae solo el nombre que conoce Linux.
* Un `tap` **nombrado explícitamente** todavía responde: `show interface tap4096` muestra lo que existe en un equipo con el par roto.

Hasta la 0.103.0, aparecían los dos. El precio era una cuenta errónea del número de placas: cada una contada dos veces, una como ella misma y otra como su `tap`.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [show running-config interface: el bloque de una interfaz](/s/wiki-es/doc/show-running-config-interface-el-bloque-de-una-interfaz-BsEQ2RTFJ6) | Cómo ver solo la configuración de una interfaz |
| [show interface terse y description](/s/wiki-es/doc/show-interface-terse-y-description-LXeBi3hb9q) | Si el puerto cayó o alguien hizo `shutdown`, y para qué sirve cada puerto |
| [show interface utilization y monitor interface](/s/wiki-es/doc/show-interface-utilization-y-monitor-interface-kiXFgJidOA) | Cuánto está pasando ahora, en una muestra o en vivo |
| [show interface drops: por qué descartó la interfaz](/s/wiki-es/doc/show-interface-drops-por-que-descarto-la-interfaz-NEk4ivVnsG) | De qué está hecho el contador de descartes de cada interfaz |
| [show interface transceiver: el módulo óptico](/s/wiki-es/doc/show-interface-transceiver-el-modulo-optico-Ay7WKsLfgz) | La luz que llega, la temperatura y los límites del módulo, y las notas de RX y CRC |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — cómo configurar lo que muestran estas pantallas
