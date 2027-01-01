# Reglas que evitan incidentes

Las reglas de operación de esta página existen porque algo ya tiró un equipo. Forma parte de [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I).


:::info
**En pocas palabras:** un cambio remoto va con `commit confirmed`; `commit` no es `save`; y un cambio en el prefijo de un pool es una decisión con ventana. Las páginas de la guía tratan de la placa del dataplane y de lo que pide cada `[FAIL]` del autotest.

:::

# Un cambio remoto va con red de seguridad

```
commit confirmed 5
```

Aplica ahora y se deshace solo en 5 minutos si usted no confirma. Si el cambio corta su propio acceso, la máquina se recupera.

* **El plazo es del equipo, no de la sesión.** Salir de la VTY, perder el SSH, cerrar la consola o reiniciar la máquina no cancela la reversión. Solo `commit` la cancela.
* **Tres cambios se convierten en** `**commit confirmed 10**` **aunque usted no lo pida:** cualquier cosa en `ssh`, cualquier cosa en `user`, y un `commit cutoff`. Son los que pueden cortar la sesión en la que usted está escribiendo.

Entregar al dataplane la placa por la que se alcanza el equipo **no** está entre ellos. El equipo lee el camino de vuelta de la placa en el arranque que la toma, y no hay ninguna ventana para confirmar esa entrega.


:::warning
**Un procedimiento que indique reiniciar, volver a entrar y escribir** `**commit**` **para conservar la placa ya no vale.** El `commit` adicional no hace nada.

:::

# `commit` no es `save`

`commit` hace que el cambio valga ahora. `save` lo graba en disco. Una configuración aplicada con `commit` y no guardada **desaparece en el próximo arranque**.

# Antes de tocar el prefijo de un pool

```
show configuration compare    qué cambia
commit check                  valida sin tocar el equipo
commit                        aplica, o rechaza si hay re-mapeo
```

El `commit check` informa el **re-mapeo** (suscriptores que cambiarían de dirección o de bloque): la cuenta exacta y dos suscriptores de ejemplo, sin tocar el equipo.


:::warning
**Si aparece re-mapeo, aplicar tira a todos los suscriptores de ese pool.** Eso es lo esperado, pero tiene que ser una decisión, con ventana. El `commit` común rechaza el cambio hasta que se pida por su nombre, con `commit remap`.

:::

# Guía

| Página | Qué responde |
|--------|--------------|
| [Reglas: qué placa toma el dataplane](/s/wiki-es/doc/reglas-que-placa-toma-el-dataplane-c24wwIGNbq) | Qué placas van al dataplane, cuál queda con Linux, y cómo elegir a mano |
| [Reglas: recuperar un equipo que quedó inalcanzable](/s/wiki-es/doc/reglas-recuperar-un-equipo-que-quedo-inalcanzable-n2KZXOIqbF) | Desde la consola, cuando el equipo salió de la red al arrancar el dataplane, y el `[FAIL]` del par `linux_cp` |
| [Reglas: murió un disco debajo del espejo de los registros](/s/wiki-es/doc/reglas-murio-un-disco-debajo-del-espejo-de-los-registros-QkLvRTIfqb) | El `[FAIL]` del espejo y cómo devolver el disco nuevo al arreglo |
| [Reglas: claves SSH que no nacieron en el equipo](/s/wiki-es/doc/reglas-claves-ssh-que-no-nacieron-en-el-equipo-lXP2wgecY3) | Por qué es una falla de seguridad y cómo generar claves nuevas |
| [Reglas: archivos que no son de la versión informada](/s/wiki-es/doc/reglas-archivos-que-no-son-de-la-version-informada-pCfqlh6i9n) | Qué verifica el autotest en los archivos instalados, y la corrección |

# Ver también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): la página que reúne este tema
