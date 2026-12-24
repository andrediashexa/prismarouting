# Primeros pasos

De la ISO al primer suscriptor traducido, en cuatro etapas. Esta página lo lleva hasta el prompt del equipo; la configuración del CGNAT, con la pantalla de cada paso, es la [página siguiente](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt).

```mermaid
flowchart LR
    A["1. Decidir<br/>determinístico o dinámico"] --> B["2. Instalar desde la ISO"]
    B --> C["3. Entrar a la VTY"]
    C --> D["4. Configurar el CGNAT<br/>paso a paso"]
```

## 1. Antes de empezar, decida dos cosas

**1. Si alguna placa debe quedar con Linux.** En un equipo con varias placas, el dataplane se queda con todas menos la que se grabó como red de gestión en la instalación. Si quiere guardar otra — VLAN de gestión, camino de backup, storage —, es `interface <placa-dos-assinantes>` en `system` > `dataplane`, que hace que el equipo reclame esa y solo esa. En un equipo de una sola placa no hay nada que decidir: va al dataplane y la dirección se va con ella.

**2. Determinístico o dinámico.**

```mermaid
flowchart TD
    Q{"¿Tiene dirección pública para<br/>TODOS los suscriptores al mismo tiempo?"}
    Q -->|Sí| DET["mode deterministic<br/>cero log de asignación<br/>la prueba es la configuración"]
    Q -->|No| DIN["mode bpa<br/>sobresuscripción posible<br/>un registro IPFIX por bloque"]
```

Cuenta rápida para el determinístico: `assinantes × block-size ÷ 64512` = cuántas direcciones públicas necesita. 200 mil suscriptores con bloques de 512 dan cerca de 1.588 direcciones — un `/21`.

## 2. Instalar

Arranque desde la ISO y escriba `install`. Pregunta disco, hostname, zona horaria, tamaño del volumen de log, red de gestión y contraseña de root **antes** de escribir un solo byte, y el disco de arranque nunca aparece en la lista de destinos. Los detalles, y la instalación no asistida, están en [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM).

## 3. Entrar

La consola o SSH caen directo en la VTY:

```
prisma>
```

El prompt lleva el nombre del equipo: `prisma>` es el de un equipo que quedó con el nombre predeterminado de la instalación, `prisma-routing`. Un equipo instalado con otro hostname, o renombrado con `hostname <nome>`, muestra `<nome>>` y, en el modo de configuración, `<nome># [edit ...]`. Las pantallas de esta wiki usan `prisma>`.

Tres cosas que valen desde el primer comando:

| Qué | Cómo funciona |
|-----|---------------|
| Salida larga | todo `show` mayor que la pantalla se detiene en `--More--`: espacio muestra la pantalla siguiente, Enter la línea siguiente, `q` o Ctrl-C detienen la salida y no la sesión. `\| no-more` al final del comando muestra todo de una vez |
| Ctrl-C | borra la línea que se está escribiendo, o interrumpe el comando en curso, y vuelve al prompt. No cierra la sesión. Durante `commit`, `rollback` y la carga de una configuración se ignora |
| Shell | `start shell` abre un shell en el sistema, y `exit` vuelve a la VTY. Solo para `root` y cuentas `prisma-admin` — ver [Acceso, login y roles](/s/wiki/doc/acceso-login-y-roles-ZiA9s69LH4) |

La VTY corre en un contenedor propio, el plano de gestión, con su cuenta y su rol. Eso no cambia nada de lo que usted escribe; está explicado en la página de acceso.


:::info
**En el primer arranque la consola queda en silencio por un rato, y es a propósito.** El equipo solo ofrece el prompt de login después de que el dataplane levantó. Si VPP demora, el prompt demora igual — el equipo no se colgó, está esperando.

El motivo es práctico: una VTY abierta antes de que el dataplane responda no puede leer la configuración del equipo, y el `configure` escrito ahí armaría un candidato incompleto. Mientras tanto, el self-test escribe el informe de arranque en la misma consola; el prompt aparece después, completo.

Si aun así usted entra en un momento en que el dataplane todavía no respondió, el `configure` rechaza y lo dice, en lugar de dejarlo trabajar sobre una lectura vacía.

:::

## 4. Configurar el CGNAT

De aquí en adelante es [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt): las placas, la dirección de cada puerto, el pool, el `commit` y el `save`, cada uno con la pantalla que muestra el equipo y cómo verificar antes de seguir.

Un equipo recién instalado ya reenvía, y elige por sí solo la placa del dataplane. Si tiene más de una placa, o necesita guardar una para Linux, lea antes [La placa del dataplane](/s/wiki/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT).

## ¿Y el enrutamiento?

Se configura en la misma VTY, en la misma sesión y con el mismo `commit`: rutas estáticas en `router static`, BGP en `router bgp`, y política de enrutamiento en `policy-options`. Lo mínimo para que el CGNAT funcione — la ruta default y el anuncio del pool — está en [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt); el BGP completo, en [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx).


:::warning
**Cuidado con la MTU.** Una interfaz sin `mtu`, y su par en Linux, comienzan en 1500, el valor predeterminado del equipo desde la 0.152.1 (en una placa que no llega a 1500, en el máximo de la placa). Un vecino con otra MTU deja la adyacencia OSPF trabada en Exchange, sin mensaje de error. Ajuste con `mtu` dentro del bloque `interface`. En un equipo instalado antes de la 0.152.1 las interfaces siguen en 9000: la actualización escribió `mtu 9000` en ellas.

:::

# Cómo verificar

* El prompt de la VTY aparece y el nombre del equipo es el que usted instaló.
* `show hardware` muestra las placas que el dataplane reclamó, y la de gestión no está entre ellas.
* Usted sabe cuál de las dos decisiones anteriores vale para su caso: lo demás es la página siguiente.

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — la configuración, con la pantalla de cada paso
* [¿Cuánta máquina y cuántas IP necesito?](/s/wiki/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg) — la cuenta rápida
* [Recetas del día a día](/s/wiki/doc/recetas-del-dia-a-dia-maiZboGbqY) — las tareas que vienen después de estar en el aire
* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool, campo por campo
* [Operación y diagnóstico](/s/wiki/doc/operacion-y-diagnostico-iHMcBJQ91I) — cuando algo no funcione
