from complementos.entrada_segura import leer_clave
from complementos.plugins import pause_and_clean
from init_db import initialize_database
from persistencia.connection import sesion
from presentation.common import cabecera, solicitar
from presentation.menu_admin import menu_admin
from presentation.menu_cliente import menu_cliente
from servicios.autenticacion import autenticar, registrar_usuario


def preparar_admin_inicial():
    with sesion() as db:
        users=db.value('SELECT COUNT(*) FROM users')
    if users:
        return
    cabecera('CONFIGURACIÓN INICIAL')
    print('Primera ejecución: registre la cuenta de administrador.')
    first=solicitar('Nombre: ')
    last=solicitar('Apellido: ')
    email=solicitar('Correo: ')
    while True:
        pwd=leer_clave('Contraseña (mínimo 8 caracteres): ')
        confirm=leer_clave('Repetir contraseña: ')
        if pwd==confirm:
            break
        print('Las contraseñas no coinciden.')
    registrar_usuario(first,last,email,pwd,role='admin')
    print('Administrador inicial creado sin contraseña predeterminada.')
    pause_and_clean()


def registro_cliente():
    cabecera('CREAR CUENTA DE CLIENTE')
    first=solicitar('Nombre: ')
    last=solicitar('Apellido: ')
    email=solicitar('Correo: ')
    pwd=leer_clave('Contraseña: ')
    confirm=leer_clave('Confirmación: ')
    if pwd!=confirm:
        raise ValueError('Las contraseñas no coinciden.')
    user_id=registrar_usuario(first,last,email,pwd,role='customer')
    print(f'Cliente #{user_id} registrado correctamente.')


def iniciar_sesion():
    cabecera('INICIAR SESIÓN')
    email=solicitar('Correo electrónico: ')
    password=leer_clave('Contraseña: ')
    user=autenticar(email,password)
    if user is None:
        print('Credenciales incorrectas.')
        pause_and_clean()
        return
    if user['role']=='admin':
        menu_admin(user)
    else:
        menu_cliente(user)


def main():
    initialize_database()
    preparar_admin_inicial()
    while True:
        cabecera('INICIO')
        print('1. Iniciar sesión')
        print('2. Registrarse como cliente')
        print('0. Salir')
        option=input('Seleccione opción: ').strip()
        if option=='0':
            print('Hasta pronto.')
            return
        try:
            if option=='1':
                iniciar_sesion()
            elif option=='2':
                registro_cliente()
                pause_and_clean()
            else:
                print('Opción no válida.')
        except (ValueError,PermissionError,RuntimeError) as error:
            print(f'Operación no realizada: {error}')
            pause_and_clean()


if __name__=='__main__':
    main()
