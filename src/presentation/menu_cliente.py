from presentation.common import cabecera, mostrar_registros, solicitar, ejecutar
from servicios.autenticacion import exigir_sesion
from servicios.paquetes import PaquetesService
from servicios.reservas import ReservasService


def consultar_paquetes():
    def operacion():
        cabecera('CATÁLOGO DE PAQUETES')
        svc=PaquetesService()
        mostrar_registros(svc.listar_paquetes(solo_activos=True))
        mostrar_registros(svc.listar_salidas(solo_disponibles=True))
        selected=solicitar('ID paquete para ver destinos (vacío para volver): ',True)
        if selected:
            mostrar_registros(svc.itinerario(selected))
    ejecutar(operacion)


def reservar(user):
    def operacion():
        cabecera('REALIZAR UNA RESERVA')
        departures=PaquetesService().listar_salidas(solo_disponibles=True)
        mostrar_registros(departures)
        if not departures:
            return
        did=solicitar('ID de salida: ')
        count=int(solicitar('Cantidad de pasajeros: '))
        if count<=0:
            raise ValueError('Se requiere al menos un pasajero.')
        passengers=[]
        for index in range(count):
            print(f'Pasajero {index+1}')
            first=solicitar('Nombre: ')
            last=solicitar('Apellido: ')
            doc=solicitar('Documento: ')
            passengers.append((first,last,doc))
        print('Datos ingresados. El sistema verificará la información y los cupos al confirmar.')
        selected=next((dep for dep in departures if str(dep['departure_id'])==did),None)
        if selected:
            print(f'Precio de referencia: ${float(selected["price"])*count:,.0f}')
        print('Validación previa finalizada.')
        print('Pago de demostración: escribe DEMO-OK. No se realiza ningún cobro real.')
        reference=solicitar('Referencia de pago de prueba: ')
        rid=ReservasService().reservar(user,did,passengers,reference)
        print(f'Reserva #{rid} confirmada. Pasajeros e itinerario guardados.')
    ejecutar(operacion)


def mis_reservas(user):
    def operacion():
        cabecera('HISTORIAL DE RESERVAS')
        svc=ReservasService()
        mostrar_registros(svc.listar_reservas(user))
        selected=solicitar('ID reserva para consultar el detalle (vacío para volver): ',True)
        if selected:
            data=svc.detalle(user,selected)
            for section,rows in data.items():
                print(f'\n{section.upper()}')
                mostrar_registros([rows] if isinstance(rows,dict) else rows)
    ejecutar(operacion)


def cancelar_reserva(user):
    def operacion():
        cabecera('CANCELACIÓN DE RESERVA')
        mostrar_registros(ReservasService().listar_reservas(user))
        rid=solicitar('ID de reserva a cancelar: ')
        confirm=solicitar('¿Confirmar cancelación? (S/N): ')
        if confirm.lower()=='s':
            ReservasService().cancelar(user,rid)
            print('Reserva cancelada y cupos restituidos.')
    ejecutar(operacion)


def menu_cliente(user):
    exigir_sesion(user)
    while True:
        cabecera(f'MENÚ CLIENTE | {user["first_name"]}')
        print('1. Consultar paquetes y salidas')
        print('2. Reservar salida')
        print('3. Historial y seguimiento')
        print('4. Cancelar reserva')
        print('0. Cerrar sesión')
        option=input('Seleccione opción: ').strip()
        if option=='0':
            return
        actions={'1': lambda:consultar_paquetes(), '2':lambda:reservar(user),
                 '3':lambda:mis_reservas(user), '4':lambda:cancelar_reserva(user)}
        action=actions.get(option)
        if action:
            action()
        else:
            print('Opción no válida.')
