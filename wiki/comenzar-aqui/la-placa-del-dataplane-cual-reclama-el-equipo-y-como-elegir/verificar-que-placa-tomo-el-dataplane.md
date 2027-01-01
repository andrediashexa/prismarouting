# Verificar qué placa tomó el dataplane

Esta página muestra cómo ver qué placas reclamó el dataplane y por qué. Un solo comando lo responde.

```
show hardware
```

Además de listar las placas, la pantalla explica la decisión. El equipo dice las dos mitades: lo que tomó y lo que dejó. Un equipo que tomara una placa en silencio sería peor que uno que pregunta. Y uno que dejara una en silencio lo dejaría sin explicación para una placa ausente.

# Lo que aparece en cada tipo de equipo

**Equipo de una sola placa, instalado con esa placa como red de gestión:**

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

**Equipo instalado sin red de gestión** (`none`, el valor por defecto): la frase dice que el dataplane se queda con todas y que ninguna placa está reservada para Linux. Entonces al equipo se lo alcanza por la consola.

**Equipo con varias placas y una reservada en la instalación:** la pantalla cuenta las placas (`The dataplane claims 2 of this box's 3 cards`). Después lista las reclamadas bajo `Claimed by the dataplane:` y la reservada bajo

```
Reserved for Linux:
```

seguida del nombre de la placa y de la frase que dice que es la red de gestión con que se instaló el equipo.

# El nombre de las placas

El nombre es siempre el que Linux le dio a la placa (`enp4s0`, `enp2s0`). El equipo mantiene ese nombre también para las placas que reclama el dataplane. Con él aparecen en `show interface` y en el prompt `[edit interface enp4s0]`.


:::info
El autotest de arranque dice lo mismo en la consola. Sirve para quien está mirando la pantalla y todavía no escribió nada.

:::

# Próximo paso

* [Elegir la placa del dataplane](/s/wiki-es/doc/elegir-la-placa-del-dataplane-vHXdKt1bXk), si la elección automática no le sirve
* Vuelva a [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT)
