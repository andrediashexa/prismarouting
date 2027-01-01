# Rechazos en el momento: interfaz que no existe y línea de FRR

Esta página muestra dos errores que la VTY detecta antes de que se conviertan en un problema: un nombre de interfaz que el equipo no tiene y una línea que FRR no entiende. También explica qué cambia en el arranque.


:::info
**En pocas palabras:** un nombre de interfaz equivocado se rechaza en el `commit` y en el `commit check`, con la lista de las interfaces que existen. Una línea de enrutamiento la verifica el propio FRR apenas usted presiona Enter; si no la acepta, no se guarda nada.

:::

# Un nombre de interfaz que no existe

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

Sin este rechazo, `interface enp2s1` (un error de tipeo de `enp2s0`) pasaría el commit limpio, aparecería en la configuración vigente y no haría nada.

* **Cuándo aparece:** en el `commit` y en el `commit check`.
* **Qué muestra:** la lista de lo que tiene el equipo. Es la misma fuente de la completación, así que usted no necesita ir a buscar.
* **Dónde vale:** en **cualquier** bloque `interface`, con cualquier declaración adentro (dirección, MTU, descripción, lado del CGNAT, VRRP, una línea de OSPF), y en el `interface <nombre> inside|outside` que el nivel `cgnat` todavía acepta.
* **Excepciones:** los nombres que **crean** una interfaz: `interface loop<n>`, `interface ae<n>` e `interface <padre>.<tag>` (el padre debe existir). Están en la página de configuración de interfaz.

**Placa que Linux tiene y el dataplane todavía no tomó.** El rechazo es otro, porque el motivo es otro: `the dataplane does not hold this card`. La placa aparece en `show hardware`. El dataplane solo toma placas cuando inicia: `system dataplane restart` se la entrega, sin reiniciar el equipo.


:::info
Una interfaz de `linux_cp` (el par que une una interfaz del dataplane con Linux) responde a **más de un nombre** cuando el `linux-name` es otro: el del dataplane (`enp1s0`) y el de Linux (`vppwan0`). Los dos se aceptan, porque los dos son reales y FRR usa el segundo. Una placa sin `linux-name` se llama `enp1s0` en los dos lados.

:::


:::warning
**En el arranque es diferente.** Una placa que el archivo guardado nombra y que el dataplane no tiene **no** tira el archivo. El equipo aplica todo lo que no depende de ella y deja esperando solo lo que depende (el bloque de la placa, las subinterfaces, las líneas de enrutamiento que la nombran). Avisa en la consola y lista lo que quedó afuera en `show configuration pending`.

En cambio, una línea que la VTY no logra leer hace que el archivo se rechace **completo**: aplicar la mitad de un archivo dejaría al equipo sosteniendo la mitad de él.

Con el dataplane inalcanzable, la verificación de nombres se **omite, no se reprueba**: una VTY que no puede hacer commit mientras el dataplane está caído no sirve para repararlo.

:::

# Una línea de FRR se verifica en el momento

Dentro de un bloque de enrutamiento, y en la raíz para las líneas que van a FRR, la línea se entrega al propio FRR para su verificación **antes** de ir a la candidata. Si no la acepta, la línea se rechaza en el prompt, con su respuesta, y no se guarda nada:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

* Es la gramática completa de FRR, y funciona incluso con el daemon del protocolo detenido.
* Un bloque que FRR rechaza no se abre.
* Si no se pudo consultar a FRR, la línea se guarda y el prompt avisa que no fue verificada. El `commit` la verifica de nuevo.

# Ver también

* [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki-es/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy): la visión general
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg): los nombres que crean una interfaz
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3): el `show configuration pending`
