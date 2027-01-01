# Primeros pasos

Esta página lo lleva de la ISO al prompt del equipo, en cuatro etapas. La configuración del CGNAT, con la pantalla de cada paso, está en la [página siguiente](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt).


:::info
**En pocas palabras:** decida dos cosas, instale desde la ISO con `install`, entre en la VTY (la línea de comandos del equipo) y siga con la configuración del CGNAT.

:::

# 1. Antes de empezar, decida dos cosas

**Si alguna placa debe quedar para Linux.** El dataplane es la parte del equipo que reenvía los paquetes. En un equipo con varias placas, se queda con todas menos la que se grabó como red de gestión en la instalación.

* ¿Quiere guardar otra placa (VLAN de gestión, camino de respaldo, storage)? Use `interface <placa-dos-assinantes>` en `system` > `dataplane`. Así el equipo reclama esa placa y solo esa.
* En un equipo de una sola placa no hay nada que decidir: la placa va al dataplane y la dirección se va con ella.

**Determinístico o dinámico.**

* **¿Tiene direcciones públicas para todos los suscriptores al mismo tiempo?** Use `mode deterministic`: cero log de asignación, la prueba es la configuración.
* **¿No las tiene?** Use `mode bpa`: sobresuscripción posible, un registro IPFIX (log de asignación) por bloque.

Cuenta rápida para el determinístico: `suscriptores × block-size ÷ 64512` = cuántas direcciones públicas necesita. 200 mil suscriptores con bloques de 512 dan unas 1.588 direcciones, un `/21`.

# 2. Instale

Arranque desde la ISO y escriba `install`. Pregunta disco, hostname, zona horaria, tamaño del volumen de log, red de gestión y contraseña de root **antes** de escribir un solo byte. El disco de arranque nunca aparece en la lista de destinos. Los detalles, y la instalación desatendida, están en [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM).

# 3. Entre en la VTY

La consola o el SSH caen directo en la VTY:

```
prisma>
```

El prompt muestra el nombre del equipo. `prisma>` es el de un equipo que quedó con el nombre por defecto de la instalación, `prisma-routing`. Un equipo instalado con otro hostname, o renombrado con `hostname <nome>`, muestra `<nome>>` y, en el modo de configuración, `<nome># [edit ...]`. Las pantallas de esta wiki usan `prisma>`.


:::info
**En el primer arranque la consola se queda en silencio un rato, y eso es a propósito.** El equipo solo ofrece el login después de que el dataplane arrancó. Vea por qué, y lo que vale desde el primer comando, en [Primer contacto con la VTY](/s/wiki-es/doc/primer-contacto-con-la-vty-kLBi6HkkZy).

:::

# 4. Configure el CGNAT

De aquí en adelante siga [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt): las placas, la dirección de cada puerto, el pool, el `commit` y el `save`, cada uno con la pantalla que muestra el equipo y cómo verificar antes de seguir.

Un equipo recién instalado ya reenvía, y elige solo la placa del dataplane. Si tiene más de una placa, o usted necesita guardar una para Linux, lea antes [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT).

## ¿Y el enrutamiento?

Se configura en la misma VTY, en la misma sesión y con el mismo `commit`:

* rutas estáticas en `router static`;
* BGP en `router bgp`;
* política de enrutamiento en `policy-options`.

Lo mínimo para que el CGNAT funcione (la ruta por defecto y el anuncio del pool) está en [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt). El BGP completo, en [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx).


:::warning
**Cuidado con la MTU** (el paquete más grande que acepta la interfaz). Una interfaz sin `mtu`, y su par en Linux, empiezan en 1500, el valor por defecto del equipo desde la 0.152.1 (en una placa que no llega a 1500, en el máximo de la placa). Un vecino con otra MTU deja la adyacencia OSPF trabada en Exchange, sin mensaje de error. Ajústela con `mtu` dentro del bloque `interface`. En un equipo instalado antes de la 0.152.1 las interfaces siguen en 9000: la actualización escribió `mtu 9000` en ellas.

:::

# Cómo saber si salió bien

* Aparece el prompt de la VTY y el nombre del equipo es el que usted instaló.
* `show hardware` muestra las placas que reclamó el dataplane, y la de gestión no está entre ellas.
* Usted sabe cuál de las dos decisiones de arriba vale para su caso. El resto está en la página siguiente.

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt): la configuración, con la pantalla de cada paso
* [¿Cuánta máquina y cuántas IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg): la cuenta rápida
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): las tareas que vienen después de estar en el aire
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): cada campo del pool, uno por uno
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): cuando algo no funcione
