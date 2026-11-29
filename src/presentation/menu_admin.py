from persistencia.repositorios import UserDAO
from presentation.common import cabecera, mostrar_registros, solicitar, ejecutar
from servicios.autenticacion import exigir_admin
from servicios.catalogo import CatalogoService
from servicios.paquetes import PaquetesService
from servicios.reservas import ReservasService


def gestionar_destinos(admin):
    catalogo=CatalogoService()
    def operacion():
        cabecera('GESTIÓN DE DESTINOS')
        print('1. Registrar destino')
        print('2. Modificar destino')
        print('3. Desactivar destino')
        print('4. Consultar destinos')
        print('5. Agregar país')
        op=solicitar('Seleccione opción: ')
        if op=='1':
            mostrar_registros(catalogo.listar_paises())
            name=solicitar('Destino: ')
            country=solicitar('ID del país: ')
            cost=solicitar('Costo base: ')
            description=solicitar('Descripción (opcional): ',True)
            nuevo=catalogo.agregar_destino(admin,name,country,cost,description)
            print(f'Destino registrado: {nuevo}')
        elif op=='2':
            mostrar_registros(catalogo.listar_destinos())
            did=solicitar('ID del destino: ')
            name=solicitar('Nuevo nombre: ')
            mostrar_registros(catalogo.listar_paises())
            country=solicitar('ID del país: ')
            cost=solicitar('Nuevo costo: ')
            description=solicitar('Descripción (opcional): ',True)
            catalogo.editar_destino(admin,did,name,country,cost,description)
            print('Destino actualizado correctamente.')
        elif op=='3':
            mostrar_registros(catalogo.listar_destinos())
            catalogo.desactivar_destino(admin,solicitar('Destino a desactivar: '))
            print('Destino desactivado. El historial de viajes no se elimina.')
        elif op=='4':
            mostrar_registros(catalogo.listar_destinos())
        elif op=='5':
            pid=catalogo.agregar_pais(admin,solicitar('Nuevo país: '))
            print(f'País registrado: {pid}')
        else:
            print('Opción inválida.')
    ejecutar(operacion)


def preparar_paquete(admin):
    catalogo=CatalogoService()
    paquetes=PaquetesService()
    def operacion():
        cabecera('PREPARACIÓN DE PAQUETE | PÁGINA 1/3')
        name=solicitar('Nombre del paquete: ')
        base=solicitar('Precio base: ')
        from dominio.reglas import texto,monto
        texto(name,'Nombre',150)
        monto(base,'Precio base')
        print('Página 1 validada.')
        cabecera('PREPARACIÓN DE PAQUETE | PÁGINA 2/3')
        mostrar_registros(catalogo.listar_destinos(solo_activos=True))
        mostrar_registros(catalogo.listar_transportes())
        count=int(solicitar('Cantidad de destinos (mínimo 2): '))
        if count<2:
            raise ValueError('El paquete necesita al menos dos destinos.')
        stops=[]
        for order in range(1,count+1):
            print(f'Orden de visita {order}:')
            did=solicitar('ID destino: ')
            tid=solicitar('ID tipo de transporte: ')
            stops.append((did,tid))
        if len({did for did,_ in stops})!=count:
            raise ValueError('Hay destinos repetidos.')
        print('Página 2 preparada. Los destinos se validarán al guardar.')
        cabecera('PREPARACIÓN DE PAQUETE | PÁGINA 3/3')
        first=solicitar('Fecha inicio (AAAA-MM-DD): ')
        last=solicitar('Fecha término (AAAA-MM-DD): ')
        slots=solicitar('Cupos de la salida: ')
        price=solicitar('Precio por persona (vacío = cálculo automático): ',True)
        from dominio.reglas import rango_fechas,entero_positivo
        rango_fechas(first,last)
        entero_positivo(slots,'Cupos')
        if price:
            monto(price,'Precio de salida')
        print('Validaciones de las páginas completadas.')
        confirm=solicitar('¿Guardar paquete y salida? (S/N): ')
        if confirm.lower()!='s':
            print('Operación cancelada sin guardar datos.')
            return
        package_id,departure_id=paquetes.crear_paquete(admin,name,base,stops,first,last,slots,price or None)
        print(f'Paquete #{package_id} y salida #{departure_id} guardados.')
    ejecutar(operacion)


def gestionar_paquetes(admin):
    paquetes=PaquetesService()
    def operacion():
        cabecera('PAQUETES Y SALIDAS')
        print('1. Listar paquetes')
        print('2. Consultar itinerario')
        print('3. Listar salidas')
        print('4. Agregar salida a paquete existente')
        print('5. Desactivar paquete')
        print('6. Cambiar estado de salida')
        option=solicitar('Opción: ')
        if option=='1':
            mostrar_registros(paquetes.listar_paquetes())
        elif option=='2':
            mostrar_registros(paquetes.itinerario(solicitar('ID paquete: ')))
        elif option=='3':
            mostrar_registros(paquetes.listar_salidas())
        elif option=='4':
            mostrar_registros(paquetes.listar_paquetes())
            pid=solicitar('ID paquete: ')
            start=solicitar('Fecha inicio (AAAA-MM-DD): ')
            end=solicitar('Fecha término (AAAA-MM-DD): ')
            slots=solicitar('Cupos: ')
            price=solicitar('Precio (vacío para cálculo automático): ',True)
            dep_id=paquetes.nueva_salida(admin,pid,start,end,slots,price or None)
            print(f'Salida creada: #{dep_id}')
        elif option=='5':
            paquetes.desactivar_paquete(admin,solicitar('ID paquete: '))
            print('Paquete desactivado.')
        elif option=='6':
            mostrar_registros(paquetes.listar_salidas())
            dep_id=solicitar('ID salida: ')
            print('Estados: Planned, In Progress, Completed, Cancelled')
            status=solicitar('Estado nuevo: ')
            paquetes.estado_salida(admin,dep_id,status)
            print('Estado actualizado.')
        else:
            print('Opción inválida.')
    ejecutar(operacion)


def gestionar_reservas(admin):
    reservations=ReservasService()
    def operacion():
        cabecera('RESERVAS Y SEGUIMIENTO')
        print('1. Listar reservas')
        print('2. Ver detalle, pasajeros y progreso')
        print('3. Actualizar progreso del pasajero')
        print('4. Cancelar reserva')
        choice=solicitar('Opción: ')
        if choice=='1':
            mostrar_registros(reservations.listar_reservas(admin, todas=True))
        elif choice=='2':
            data=reservations.detalle(admin,solicitar('ID reserva: '))
            for section,records in data.items():
                print(f'\n{section.upper()}')
                mostrar_registros([records] if isinstance(records,dict) else records)
        elif choice=='3':
            data=reservations.detalle(admin,solicitar('ID reserva para ver avances: '))
            mostrar_registros(data['progress'])
            pid=solicitar('ID del registro de progreso: ')
            print('Estados: Planned, In Progress, Completed, Cancelled')
            status=solicitar('Estado nuevo: ')
            reservations.actualizar_progreso(admin,pid,status)
            print('Seguimiento actualizado.')
        elif choice=='4':
            reservations.cancelar(admin,solicitar('ID de reserva: '))
            print('Reserva cancelada. Los cupos se restituyeron.')
        else:
            print('Opción inválida.')
    ejecutar(operacion)


def administrar_usuarios(admin):
    from complementos.entrada_segura import leer_clave
    from servicios.autenticacion import registrar_usuario
    def operacion():
        cabecera('CUENTAS DE USUARIO')
        print('1. Listar usuarios')
        print('2. Crear cuenta de administrador')
        choice=solicitar('Opción: ')
        if choice=='1':
            mostrar_registros(UserDAO().list_users())
        elif choice=='2':
            name=solicitar('Nombre: ')
            lastname=solicitar('Apellido: ')
            email=solicitar('Correo: ')
            password=leer_clave('Contraseña segura: ')
            uid=registrar_usuario(name,lastname,email,password,role='admin',admin=admin)
            print(f'Administrador #{uid} registrado.')
        else:
            print('Opción inválida.')
    ejecutar(operacion)


def menu_admin(user):
    exigir_admin(user)
    while True:
        cabecera(f'PANEL ADMINISTRADOR | {user["first_name"]}')
        print('1. Gestión de destinos y países')
        print('2. Preparar paquete (formulario de tres páginas)')
        print('3. Consultar paquetes y administrar salidas')
        print('4. Gestionar reservas y seguimiento')
        print('5. Usuarios')
        print('0. Cerrar sesión')
        option=input('Seleccione una opción: ').strip()
        if option=='0':
            return
        actions={'1':gestionar_destinos,'2':preparar_paquete,'3':gestionar_paquetes,
                 '4':gestionar_reservas,'5':administrar_usuarios}
        action=actions.get(option)
        if action:
            action(user)
        else:
            print('Opción no válida.')
