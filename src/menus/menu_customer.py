from complementos.plugins import clean_screen
from complementos.validation import (
    FormCancelled,
    MAX_PASSENGERS,
    read_choice,
    read_confirmation,
    read_demo_payment,
    read_document,
    read_identifier,
    read_integer,
    read_text,
)
from menus.common import (
    display_departures_table,
    display_itinerary_table,
    display_packages_table,
    display_passengers_table,
    display_progress_history,
    display_progress_table,
    display_reservation_details,
    display_reservations_table,
    run_action,
    show_header,
)
from servicios.authentication import require_customer
from servicios.packages import PackageService
from servicios.reservations import ReservationService


def _complete_booking(user, departures, preselected_departure_id=None):
    if not departures:
        print('No hay salidas disponibles para reservar en este momento.')
        return
    if preselected_departure_id is None:
        departure_id = read_identifier('ID de salida a reservar: ', departures, 'departure_id')
    else:
        departure_id = preselected_departure_id
    selected = next(dep for dep in departures if dep['departure_id'] == departure_id)
    maximum = min(MAX_PASSENGERS, int(selected['available_slots']))
    if maximum < 1:
        raise ValueError('Esta salida ya no tiene cupos disponibles.')
    count = read_integer('Cantidad de pasajeros: ', 'Cantidad de pasajeros', 1, maximum)
    passengers = []
    documents = set()
    for index in range(count):
        print(f'Pasajero {index + 1}')
        first = read_text('Nombre: ', 'Nombre del pasajero', 80, kind='person')
        last = read_text('Apellido: ', 'Apellido del pasajero', 80, kind='person')
        while True:
            document = read_document('Documento (RUT o Pasaporte): ')
            if document not in documents:
                break
            print('Ese documento ya está en esta reserva. Ingrese otro.')
        documents.add(document)
        passengers.append((first, last, document))
    estimated = float(selected['price']) * count
    print(f'Precio total de referencia: ${estimated:,.0f}')
    print('Los datos y cupos serán verificados al confirmar la reserva.')
    print('Pago de demostración: escriba DEMO-OK. No se realiza ningún cobro real.')
    reference = read_demo_payment('Referencia de pago de prueba: ')
    if not read_confirmation('¿Confirmar reserva? (S/N): '):
        print('Reserva cancelada sin guardar datos ni descontar cupos.')
        return
    reservation_id = ReservationService().book(user, departure_id, passengers, reference)
    print(f'Reserva #{reservation_id} confirmada. Pasajeros e itinerario guardados.')


def browse_and_book(user):
    require_customer(user)

    def operation():
        show_header('CATÁLOGO DE PAQUETES Y RESERVAS')
        service = PackageService()
        packages = service.list_packages(active_only=True)
        departures = service.list_departures(available_only=True)
        display_packages_table(packages)
        display_departures_table(departures)
        print()
        selected = read_identifier(
            'ID del paquete para ver su itinerario (Enter para omitir): ',
            packages,
            'package_id',
            optional=True,
        )
        package_departures = departures
        if selected is not None:
            clean_screen()
            show_header(f'ITINERARIO | PAQUETE #{selected}')
            display_itinerary_table(service.get_itinerary(selected))
            package_departures = [dep for dep in departures if dep['package_id'] == selected]
            display_departures_table(package_departures)
        if package_departures and read_confirmation('\n¿Desea reservar una salida ahora? (S/N): '):
            clean_screen()
            show_header('REALIZAR UNA RESERVA')
            display_departures_table(package_departures)
            _complete_booking(user, package_departures)

    run_action(operation)


def my_reservations(user):
    require_customer(user)

    def operation():
        show_header('HISTORIAL DE RESERVAS')
        service = ReservationService()
        records = service.list_reservations(user)
        display_reservations_table(records)
        if not records:
            return
        print()
        selected = read_identifier('ID de reserva para consultar (Enter para volver): ', records, 'reservation_id', optional=True)
        if selected is not None:
            data = service.get_details(user, selected)
            clean_screen()
            show_header(f'DETALLE DE RESERVA #{selected}')
            display_reservation_details(data)
            print('\n1. Ver historial de seguimiento de una etapa')
            print('0. Volver')
            option = read_choice('Seleccione una opción: ', ('0', '1'))
            if option == '1':
                clean_screen()
                show_header(f'SEGUIMIENTO | RESERVA #{selected}')
                display_passengers_table(data['passengers'])
                passenger_id = read_identifier('ID del pasajero: ', data['passengers'], 'reservation_passenger_id')
                stages = [item for item in data['progress'] if item['reservation_passenger_id'] == passenger_id]
                clean_screen()
                show_header(f'ETAPAS DEL PASAJERO #{passenger_id}')
                display_progress_table(stages)
                progress_id = read_identifier('ID del avance de la etapa: ', stages, 'progress_id')
                history = service.get_progress_history(user, selected, progress_id)
                clean_screen()
                display_progress_history(history)

    run_action(operation)


def cancel_reservation(user):
    require_customer(user)

    def operation():
        show_header('CANCELACIÓN DE RESERVA')
        service = ReservationService()
        rows = service.list_reservations(user)
        display_reservations_table(rows)
        active = [row for row in rows if row['status'] == 'confirmed']
        if not active:
            print('\nNo tienes reservas confirmadas disponibles para cancelar.')
            return
        print()
        reservation_id = read_identifier('ID de reserva a cancelar: ', active, 'reservation_id')
        if read_confirmation('¿Confirmar cancelación? (S/N): '):
            service.cancel(user, reservation_id)
            print('Reserva cancelada y cupos restituidos.')

    run_action(operation)


def customer_menu(user):
    require_customer(user)
    while True:
        require_customer(user)
        show_header(f'MENÚ CLIENTE | {user["first_name"]}')
        print('1. Consultar paquetes y reservar')
        print('2. Historial y seguimiento')
        print('3. Cancelar reserva')
        print('0. Cerrar sesión')
        try:
            option = read_choice('Seleccione opción: ', ('0', '1', '2', '3'))
        except FormCancelled:
            print('Regresando al inicio.')
            return
        if option == '0':
            return
        actions = {'1': browse_and_book, '2': my_reservations, '3': cancel_reservation}
        actions[option](user)