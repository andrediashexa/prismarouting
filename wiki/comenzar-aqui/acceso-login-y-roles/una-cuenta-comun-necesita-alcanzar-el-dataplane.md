# Una cuenta común necesita alcanzar el dataplane

Esta página muestra cómo crear la primera cuenta de operador y verificar que su rol funciona de verdad en el equipo.

# Por qué importa

Los roles solo valen algo si quien no es `root` puede configurar el equipo. Si solo `root` puede, todo operador se vuelve `root`. Entonces los roles no son flojos, son **decorativos**, que es peor: el equipo anuncia un límite que no tiene.

En un appliance instalado a partir de la **0.39.0** esto está resuelto. El autotest de arranque lo verifica **haciendo la llamada** con una cuenta que existe de verdad, y no revisando permisos de archivo ni fabricando la pertenencia a un grupo para poder responder que sí.

# 1. Equipo recién instalado: todavía no hay cuenta

En un equipo recién instalado todavía no existe ninguna cuenta de operador, y el autotest lo dice, en lugar de responder por cuentas que no existen:

```
[info] no operator account exists yet: only root can use this box
       create one with 'user <name>' and give it a role
```

# 2. Cree la cuenta

La cuenta se crea en la propia VTY, con el rol `administrator` o `cgnat-operator` (sin rol, es de solo lectura):

```
prisma> configure
prisma# [edit] user <nome>
prisma# [edit user <nome>] role administrator
prisma# [edit user <nome>] commit
```

El resto (contraseña, clave SSH, eliminar la cuenta) está en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# Cómo saber si salió bien

Después de que usted crea la cuenta y le da un rol, el mismo autotest pasa a **nombrar** la cuenta que alcanza el dataplane:

```
[ ok ] the binary API works for netadm, an account that really has the group
```

## Si aparece `[FAIL]`

Los roles no están funcionando en ese equipo: todos los que necesiten configurar van a necesitar `root`. Hay dos formas, y piden acciones distintas.

**La cuenta tiene rol, pero no alcanza el dataplane:**

```
[FAIL] netadm has role administrator and is in none of: vpp frr frrvty
      the role cannot be exercised: VPP's sockets are group vpp
      and /etc/frr is group frr. Re-apply the role from the VTY:
      configure / user netadm / role administrator / commit
```

Recibió el rol y quedó fuera de los grupos que abren los sockets del dataplane y del enrutamiento. Entonces **todo comando que ejecute falla por permisos**, incluidos los de lectura, y el mensaje parece un rechazo de autorización sin serlo. Reaplicar el rol por la VTY, como dice la propia línea, rehace las pertenencias.

**Ninguna cuenta alcanza el dataplane:**

```
[FAIL] no account on this box is in group vpp: only root can use the API
```

Antes de repartir cuentas por rol, resuelva esto. Si no, los roles existen en el papel y no en la máquina.


:::warning
Los medios anteriores a la **0.37.0** no instalaban el componente que atiende esa llamada, y en la 0.37.0 y la 0.38.x respondía solo para `root`. En un equipo instalado con un medio anterior a la 0.39.0, verifique esa línea antes de repartir cuentas por rol.

:::

# Próximo paso

[Usar prismash en scripts](/s/wiki-es/doc/usar-prismash-en-scripts-ARTyjCZnAK)
