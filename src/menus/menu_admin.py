from complementos.validation import (
    MAX_SLOTS,
    MAX_STOPS,
    MAX_COUNTRY_LENGTH,
    MAX_DESTINATION_LENGTH,
    MAX_PACKAGE_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    read_amount,
    read_choice,
    read_confirmation,
    read_date,
    read_end_date,
    read_identifier,
    read_integer,
    read_query_date,
    read_text,
)
from menus.common import SECTION_LABELS, choose_trip_status, display_progress_history, display_records, run_action, show_header
from servicios.authentication import require_admin
from servicios.catalog import CatalogService
from servicios.packages import PackageService
from servicios.reservations import ReservationService


def manage_destinations(admin):
    catalog = CatalogService()

    def operation():
        show_header('GESTIÓN DE DESTINOS')
        print('1. Registrar destino')
        print('2. Modificar destino')
        print('3. Desactivar destino')
        print('4. Consultar destinos')
        print('5. Agregar país')
        option = read_choice('Seleccione una opción: ', ('1', '2', '3', '4', '5'))
        if option in ('1', '2'):
            destination_id = None
            if option == '2':
                destinations = catalog.list_destinations()
                display_records(destinations)
                destination_id = read_identifier('ID del destino: ', destinations, 'destination_id')
            name = read_text('Nombre del destino: ', 'Destino', MAX_DESTINATION_LENGTH)
            countries = catalog.list_countries()
            display_records(countries)
            country_id = read_identifier('ID del país: ', countries, 'country_id')
            cost = read_amount('Costo base: ', 'Costo base')
            description = read_text('Descripción (opcional): ', 'Descripción', MAX_DESCRIPTION_LENGTH, kind='description', optional=True)
            if option == '1':
                new_id = catalog.add_destination(admin, name, country_id, cost, description)
                print(f'Destino registrado: {new_id}')
            else:
                catalog.update_destination(admin, destination_id, name, country_id, cost, description)
                print('Destino actualizado correctamente.')
        elif option == '3':
            destinations = catalog.list_destinations(active_only=True)
            display_records(destinations)
            destination_id = read_identifier('ID del destino a desactivar: ', destinations, 'destination_id')
            if read_confirmation('¿Confirmar desactivación? (S/N): '):
                catalog.deactivate_destination(admin, destination_id)
                print('Destino desactivado. El historial no se elimina.')
        elif option == '4':
            display_records(catalog.list_destinations())
        else:
            name = read_text('Nuevo país: ', 'País', MAX_COUNTRY_LENGTH)
            country_id = catalog.add_country(admin, name)
            print(f'País registrado: {country_id}')

    run_action(operation)


def prepare_package(admin):
    catalog = CatalogService()
    packages = PackageService()

    def operation():
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 1/3')
        name = read_text('Nombre del paquete: ', 'Nombre del paquete', MAX_PACKAGE_LENGTH)
        base = read_amount('Precio base: ', 'Precio base')
        print('Página 1 validada.')
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 2/3')
        destinations = catalog.list_destinations(active_only=True)
        transports = catalog.list_transports()
        display_records(destinations)
        display_records(transports)
        maximum = min(MAX_STOPS, len(destinations))
        if maximum < 2 or not transports:
            raise ValueError('Se necesitan al menos dos destinos activos y un transporte registrado.')
        count = read_integer('Cantidad de destinos (mínimo 2): ', 'Cantidad de destinos', 2, maximum)
        stops = []
        seen = set()
        for order in range(1, count + 1):
            print(f'Orden de visita {order}:')
            while True:
                destination_id = read_identifier('ID del destino: ', destinations, 'destination_id')
                if destination_id not in seen:
                    break
                print('Ese destino ya fue seleccionado. Ingrese otro.')
            transport_id = read_identifier('ID de transporte: ', transports, 'transport_type_id')
            stops.append((destination_id, transport_id))
            seen.add(destination_id)
        estimated = packages.validate_stops(stops)
        print(f'Página 2 validada. Costo estimado de destinos: ${estimated:,.0f}')
        show_header('PREPARACIÓN DE PAQUETE | PÁGINA 3/3')
        start = read_date('Fecha de inicio (AAAA-MM-DD): ', 'Fecha de inicio')
        end = read_end_date('Fecha de término (AAAA-MM-DD): ', start)
        slots = read_integer('Cupos de la salida: ', 'Cupos', 1, MAX_SLOTS)
        price = read_amount('Precio por persona (vacío = cálculo automático): ', 'Precio por persona', optional=True)
        if price is None and base + estimated > 9999999999.99:
            raise ValueError('El precio calculado supera el máximo permitido por la base de datos.')
        print('Las tres páginas fueron validadas correctamente.')
        if not read_confirmation('¿Guardar paquete y salida? (S/N): '):
            print('Operación cancelada sin guardar datos.')
            return
        package_id, departure_id = packages.create_package(admin, name, base, stops, start, end, slots, price)
        print(f'Paquete #{package_id} y salida #{departure_id} guardados.')

    run_action(operation)


def manage_packages(admin):
    packages = PackageService()

    def operation():
        show_header('PAQUETES Y SALIDAS')
        print('1. Listar paquetes')
        print('2. Consultar itinerario')
        print('3. Listar salidas')
        print('4. Agregar salida a paquete existente')
        print('5. Desactivar paquete')
        print('6. Cambiar estado de salida')
        option = read_choice('Opción: ', ('1', '2', '3', '4', '5', '6'))
        if option == '1':
            display_records(packages.list_packages())
        elif option == '2':
            rows = packages.list_packages()
            display_records(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            display_records(packages.get_itinerary(package_id))
        elif option == '3':
            display_records(packages.list_departures())
        elif option == '4':
            rows = packages.list_packages(active_only=True)
            display_records(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            start = read_date('Fecha de inicio (AAAA-MM-DD): ', 'Fecha de inicio')
            end = read_end_date('Fecha de término (AAAA-MM-DD): ', start)
            slots = read_integer('Cupos: ', 'Cupos', 1, MAX_SLOTS)
            price = read_amount('Precio por persona (vacío = cálculo automático): ', 'Precio por persona', optional=True)
            departure_id = packages.create_departure(admin, package_id, start, end, slots, price)
            print(f'Salida creada: #{departure_id}')
        elif option == '5':
            rows = packages.list_packages(active_only=True)
            display_records(rows)
            package_id = read_identifier('ID del paquete: ', rows, 'package_id')
            if read_confirmation('¿Confirmar desactivación? (S/N): '):
                packages.deactivate_package(admin, package_id)
                print('Paquete desactivado.')
        else:
            rows = packages.list_departures()
            display_records(rows)
            departure_id = read_identifier('ID de salida: ', rows, 'departure_id')
            status = choose_trip_status()
            packages.update_departure_status(admin, departure_id, status)
            print('Estado actualizado.')

    run_action(operation)


def manage_reservations(admin):
    reservations = ReservationService()

    def operation():
        show_header('RESERVAS Y SEGUIMIENTO')
        print('1. Listar reservas')
        print('2. Ver detalle, pasajeros y progreso')
        print('3. Actualizar progreso del pasajero')
        print('4. Cancelar reserva')
        print('5. Consultar pasajeros con filtros')
        print('6. Consultar historial de seguimiento')
        option = read_choice('Opción: ', ('1', '2', '3', '4', '5', '6'))
        if option == '5':
            show_header('CONSULTA DE PASAJEROS')
            print('Deje el ID del paquete vacío para consultar todos los paquetes.')
            packages = PackageService().list_packages()
            display_records(packages)
            package_id = read_identifier('ID del paquete (vacío = todos): ', packages, 'package_id', optional=True)
            print('Filtre por fecha de salida. Puede dejar cualquiera de las fechas vacía.')
            start = read_query_date('Fecha desde (AAAA-MM-DD, opcional): ', 'Fecha desde')
            end = read_query_date('Fecha hasta (AAAA-MM-DD, opcional): ', 'Fecha hasta', start=start)
            print('1. Todos los estados')
            print('2. Planificado')
            print('3. En progreso')
            print('4. Completado')
            print('5. Cancelado')
            states = {'1': None, '2': 'Planned', '3': 'In Progress', '4': 'Completed', '5': 'Cancelled'}
            status = states[read_choice('Estado del pasajero: ', states)]
            results = reservations.get_passengers_by_filters(admin, package_id, start, end, status)
            print(f'Pasajeros encontrados: {len(results)}')
            display_records(results)
            return
        records = reservations.list_reservations(admin, all_records=True)
        if option == '1':
            display_records(records)
            return
        display_records(records)
        reservation_id = read_identifier('ID de reserva: ', records, 'reservation_id')
        if option == '2':
            data = reservations.get_details(admin, reservation_id)
            for section, rows in data.items():
                print(f'\n{SECTION_LABELS.get(section, section.upper())}')
                display_records([rows] if isinstance(rows, dict) else rows)
        elif option == '3':
            data = reservations.get_details(admin, reservation_id)
            display_records(data['progress'])
            progress_id = read_identifier('ID del registro de progreso: ', data['progress'], 'progress_id')
            status = choose_trip_status()
            notes = read_text('Observación (opcional): ', 'Observación', MAX_DESCRIPTION_LENGTH, kind='description', optional=True)
            if read_confirmation('¿Confirmar actualización? (S/N): '):
                changed = reservations.update_progress(admin, progress_id, status, notes)
                if changed:
                    print('Progreso actualizado y cambio guardado en el historial.')
                else:
                    print('El estado ya era el seleccionado. No se agregó un cambio duplicado.')
        elif option == '6':
            data = reservations.get_details(admin, reservation_id)
            display_records(data['passengers'])
            passenger_id = read_identifier('ID del pasajero: ', data['passengers'], 'reservation_passenger_id')
            stages = [item for item in data['progress'] if item['reservation_passenger_id'] == passenger_id]
            display_records(stages)
            progress_id = read_identifier('ID del avance de la etapa: ', stages, 'progress_id')
            history = reservations.get_progress_history(admin, reservation_id, progress_id)
            display_progress_history(history, detailed=True)
        else:
            if read_confirmation('¿Confirmar cancelación? (S/N): '):
                reservations.cancel(admin, reservation_id)
                print('Reserva cancelada. Los cupos se restituyeron.')

    run_action(operation)


def admin_menu(user):
    require_admin(user)
    while True:
        require_admin(user)
        show_header(f'PANEL ADMINISTRADOR | {user["first_name"]}')
        print('1. Gestión de destinos y países')
        print('2. Preparar paquete (formulario de tres páginas)')
        print('3. Consultar paquetes y administrar salidas')
        print('4. Gestionar reservas y seguimiento')
        print('0. Cerrar sesión')
        option = read_choice('Seleccione una opción: ', ('0', '1', '2', '3', '4'))
        if option == '0':
            return
        actions = {'1': manage_destinations, '2': prepare_package, '3': manage_packages, '4': manage_reservations}
        actions[option](user)
