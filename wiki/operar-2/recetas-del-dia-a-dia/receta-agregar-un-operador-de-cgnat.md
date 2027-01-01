# Receta: agregar un operador de CGNAT

Esta receta crea una cuenta que solo puede tocar el CGNAT, con login por clave SSH.

# Paso a paso


1. **Cree la cuenta con el rol:**

   ```
   configure
    user joao
     role cgnat-operator
     ssh-key ssh-ed25519 AAAAC3Nza... joao@noc
     exit
    commit
    exit
   save
   ```
2. **Si va a usar contraseña**, es un **hash crypt**, nunca texto plano. Genere el hash con:

   ```sh
   openssl passwd -6
   ```


:::warning
**Sin la línea** `**role**`**, la cuenta entra como solo lectura.** Es el `role` el que decide qué puede cambiar. El `commit` lo materializa en los grupos del sistema, agregando los que exige el rol y quitando los que ya no exige.

:::

| `role` | Puede cambiar |
|------|---------------|
| `administrator` | todo: enrutamiento, sistema, cuentas y CGNAT |
| `cgnat-operator` | solo CGNAT    |
| ausente | solo lectura  |

# Cómo saber si salió bien

Ejecute `show running-config`: el rol aparece dentro del bloque de la cuenta.

Una promoción hecha directamente en el grupo, por fuera de la VTY, se deshace en el commit siguiente.

# Ver también

* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY)
