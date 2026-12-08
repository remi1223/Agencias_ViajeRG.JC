from complementos.plugins import clean_screen, pause_and_clean
from complementos.validation import FormCancelled, read_choice


FIELD_LABELS = {
    'user_id': 'ID de usuario',
    'first_name': 'Nombre',
    'last_name': 'Apellido',
    'email': 'Correo',
    'role': 'Rol',
    'country_id': 'ID de país',
    'name': 'Nombre',
    'country': 'País',
    'destination_id': 'ID de destino',
    'destination': 'Destino',
    'description': 'Descripción',
    'base_cost': 'Costo base',
    'is_active': 'Activo',
    'transport_type_id': 'ID de transporte',
    'transport': 'Transporte',
    'trip_status_id': 'ID de estado',
    'trip_status': 'Estado del viaje',
    'package_id': 'ID de paquete',
    'package_name': 'Paquete',
    'base_price': 'Precio base',
    'destinations_count': 'Cantidad de destinos',
    'visit_order': 'Orden de visita',
    'departure_id': 'ID de salida',
    'start_date': 'Fecha de inicio',
    'end_date': 'Fecha de término',
    'available_slots': 'Cupos disponibles',
    'price': 'Precio',
    'reservation_id': 'ID de reserva',
    'reservation_date': 'Fecha de reserva',
    'number_of_people': 'Número de pasajeros',
    'total_amount': 'Monto total',
    'status': 'Estado',
    'reservation_passenger_id': 'ID de pasajero',
    'document_number': 'Documento',
    'itinerary_id': 'ID de itinerario',
    'destination_name': 'Destino',
    'transport_name': 'Transporte',
    'agreed_cost': 'Costo contratado',
    'progress_id': 'ID de avance',
    'completed_stages': 'Etapas completadas',
    'total_stages': 'Total de etapas',
    'started_at': 'Inicio de etapa',
    'completed_at': 'Término de etapa',
    'responsible_user_id': 'ID de responsable',
    'history_id': 'ID de cambio',
    'changed_at': 'Fecha y hora',
    'notes': 'Observación',
}

VALUE_LABELS = {
    'Planned': 'Planificado',
    'In Progress': 'En progreso',
    'Completed': 'Completado',
    'Cancelled': 'Cancelado',
    'confirmed': 'Confirmada',
    'cancelled': 'Cancelada',
    'admin': 'Administrador',
    'customer': 'Cliente',
    'Plane': 'Avión',
    'Bus': 'Autobús',
    'Train': 'Tren',
    'Car': 'Automóvil',
    'Boat': 'Barco',
    'Private Transfer': 'Traslado privado',
    'Ferry': 'Transbordador',
    'Minibus': 'Minibús',
    'Metro': 'Metro',
    'Bicycle': 'Bicicleta',
}

SECTION_LABELS = {
    'reservation': 'RESERVA',
    'passengers': 'PASAJEROS',
    'itinerary': 'ITINERARIO',
    'progress': 'SEGUIMIENTO',
}


def show_header(title):
    clean_screen()
    print('\n' + '=' * 63)
    print(f'  VIAJES AVENTURA | {title}')
    print('=' * 63)
    print('  Escriba CANCELAR en cualquier entrada para volver sin guardar.')


def display_records(rows):
    if not rows:
        print('No hay registros disponibles.')
        return
    for row in rows:
        cells = []
        for key, value in row.items():
            label = FIELD_LABELS.get(key, key.replace('_', ' ').capitalize())
            if key == 'is_active':
                shown = 'Sí' if value else 'No'
            else:
                shown = VALUE_LABELS.get(value, value) if isinstance(value, str) else value
            cells.append(f'{label}: {shown}')
        print(' | '.join(cells))


def choose_trip_status():
    options = {'1': 'Planned', '2': 'In Progress', '3': 'Completed', '4': 'Cancelled'}
    print('1. Planificado')
    print('2. En progreso')
    print('3. Completado')
    print('4. Cancelado')
    return options[read_choice('Seleccione el estado: ', options)]


def run_action(func):
    try:
        func()
    except FormCancelled:
        print('Operación cancelada. No se guardaron datos nuevos de este formulario.')
    except (ValueError, PermissionError, RuntimeError) as error:
        print(f'Operación no realizada: {error}')
    pause_and_clean()


def _format_money(value):
    return f"${float(value):,.0f}"


def display_countries_table(countries):
    print('\nPAÍSES REGISTRADOS')
    if not countries:
        print('No hay países registrados.')
        return
    header = f"{'ID':<4} | {'Nombre del País':<30}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for country in countries:
        print(f"{country['country_id']:<4} | {str(country['name'])[:30]:<30}")
    print('-' * len(header))


def display_destinations_table(destinations):
    print('\nDESTINOS TURÍSTICOS')
    if not destinations:
        print('No hay destinos disponibles.')
        return
    max_desc = max(
        len('Descripción'),
        *(len(str(dest.get('description') or '-')) for dest in destinations),
    )
    header = (
        f"{'ID':<4} | {'Destino':<22} | {'País':<16} | "
        f"{'Costo Base':>13} | {'Estado':<10} | {'Descripción':<{max_desc}}"
    )
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for dest in destinations:
        status = 'Activo' if dest.get('is_active') else 'Inactivo'
        name = str(dest.get('name', ''))[:22]
        country = str(dest.get('country', ''))[:16]
        desc = str(dest.get('description') or '-')
        print(
            f"{dest['destination_id']:<4} | "
            f"{name:<22} | "
            f"{country:<16} | "
            f"{_format_money(dest['base_cost']):>13} | "
            f"{status:<10} | "
            f"{desc}"
        )
    print('-' * len(header))


def display_transports_table(transports):
    print('\nMEDIOS DE TRANSPORTE')
    if not transports:
        print('No hay medios de transporte registrados.')
        return
    header = f"{'ID':<4} | {'Transporte':<28}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for tr in transports:
        label = VALUE_LABELS.get(tr.get('name'), tr.get('name', ''))[:28]
        print(f"{tr['transport_type_id']:<4} | {label:<28}")
    print('-' * len(header))


def display_packages_table(packages):
    print('\nPAQUETES TURÍSTICOS')
    if not packages:
        print('No hay paquetes disponibles.')
        return
    header = f"{'ID':<4} | {'Nombre del Paquete':<32} | {'Precio Base':>13} | {'Destinos':>8} | {'Estado':<10}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for pkg in packages:
        status = 'Activo' if pkg.get('is_active') else 'Inactivo'
        name = str(pkg['name'])[:32]
        print(
            f"{pkg['package_id']:<4} | "
            f"{name:<32} | "
            f"{_format_money(pkg['base_price']):>13} | "
            f"{pkg.get('destinations_count', 0):>8} | "
            f"{status:<10}"
        )
    print('-' * len(header))


def display_departures_table(departures):
    print('\nSALIDAS PROGRAMADAS')
    if not departures:
        print('No hay salidas disponibles.')
        return
    header = (
        f"{'ID':<4} | {'Paquete':<28} | {'Inicio':<10} | {'Término':<10} | "
        f"{'Precio/Pers.':>13} | {'Cupos':>5} | {'Estado':<12}"
    )
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for dep in departures:
        name = str(dep.get('package_name', ''))[:28]
        status = VALUE_LABELS.get(dep.get('trip_status'), dep.get('trip_status', ''))
        print(
            f"{dep['departure_id']:<4} | "
            f"{name:<28} | "
            f"{str(dep['start_date']):<10} | "
            f"{str(dep['end_date']):<10} | "
            f"{_format_money(dep['price']):>13} | "
            f"{dep['available_slots']:>5} | "
            f"{status:<12}"
        )
    print('-' * len(header))


def display_itinerary_table(stops):
    print('\nITINERARIO DEL PAQUETE')
    if not stops:
        print('Este paquete no tiene etapas registradas.')
        return
    header = f"{'Orden':<5} | {'Destino':<26} | {'Transporte':<20} | {'Costo Base':>13}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for stop in stops:
        dest = str(stop.get('destination', ''))[:26]
        trans = VALUE_LABELS.get(stop.get('transport'), stop.get('transport', ''))[:20]
        print(
            f"{stop['visit_order']:<5} | "
            f"{dest:<26} | "
            f"{trans:<20} | "
            f"{_format_money(stop['base_cost']):>13}"
        )
    print('-' * len(header))


def display_reservations_table(reservations):
    print('\nRESERVAS')
    if not reservations:
        print('No hay reservas registradas.')
        return
    has_email = any('email' in r for r in reservations)
    if has_email:
        header = (
            f"{'ID':<4} | {'Cliente':<24} | {'Paquete':<24} | {'Inicio':<10} | "
            f"{'Pers.':>5} | {'Total':>12} | {'Estado':<11}"
        )
    else:
        header = (
            f"{'ID':<4} | {'Paquete':<28} | {'Inicio':<10} | {'Término':<10} | "
            f"{'Pers.':>5} | {'Total':>12} | {'Estado':<11}"
        )
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for res in reservations:
        status = VALUE_LABELS.get(res.get('status'), res.get('status', ''))
        if has_email:
            email = str(res.get('email', ''))[:24]
            pkg = str(res.get('package_name', ''))[:24]
            print(
                f"{res['reservation_id']:<4} | "
                f"{email:<24} | "
                f"{pkg:<24} | "
                f"{str(res.get('start_date', '')):<10} | "
                f"{res['number_of_people']:>5} | "
                f"{_format_money(res['total_amount']):>12} | "
                f"{status:<11}"
            )
        else:
            pkg = str(res.get('package_name', ''))[:28]
            print(
                f"{res['reservation_id']:<4} | "
                f"{pkg:<28} | "
                f"{str(res.get('start_date', '')):<10} | "
                f"{str(res.get('end_date', '')):<10} | "
                f"{res['number_of_people']:>5} | "
                f"{_format_money(res['total_amount']):>12} | "
                f"{status:<11}"
            )
    print('-' * len(header))


def display_passengers_table(passengers):
    print('\nPASAJEROS DE LA RESERVA')
    if not passengers:
        print('No hay pasajeros registrados.')
        return
    header = f"{'ID':<4} | {'Nombre':<22} | {'Apellido':<22} | {'Documento / RUT':<18}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for p in passengers:
        print(
            f"{p['reservation_passenger_id']:<4} | "
            f"{str(p['first_name'])[:22]:<22} | "
            f"{str(p['last_name'])[:22]:<22} | "
            f"{str(p['document_number'])[:18]:<18}"
        )
    print('-' * len(header))


def display_reservation_itinerary_table(itinerary):
    print('\nITINERARIO CONTRATADO')
    if not itinerary:
        print('No hay etapas registradas.')
        return
    header = f"{'Orden':<5} | {'Destino':<26} | {'Transporte':<20} | {'Costo Acordado':>14}"
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for stage in itinerary:
        dest = str(stage.get('destination_name', ''))[:26]
        trans = VALUE_LABELS.get(stage.get('transport_name'), stage.get('transport_name', ''))[:20]
        print(
            f"{stage['visit_order']:<5} | "
            f"{dest:<26} | "
            f"{trans:<20} | "
            f"{_format_money(stage['agreed_cost']):>14}"
        )
    print('-' * len(header))


def display_progress_table(progress_rows):
    print('\nSEGUIMIENTO POR PASAJERO Y ETAPA')
    if not progress_rows:
        print('No hay registros de seguimiento.')
        return
    header = (
        f"{'ID':<4} | {'Pasajero':<24} | {'Etapa':<22} | "
        f"{'Estado':<13} | {'Inicio':<10} | {'Término':<10}"
    )
    print('-' * len(header))
    print(header)
    print('-' * len(header))
    for row in progress_rows:
        full_name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()[:24]
        stage_label = f"{row.get('visit_order', '')}. {row.get('destination_name', '')}"[:22]
        status = VALUE_LABELS.get(row.get('trip_status'), row.get('trip_status', ''))
        started = str(row.get('started_at') or '-')[:10]
        completed = str(row.get('completed_at') or '-')[:10]
        print(
            f"{row['progress_id']:<4} | "
            f"{full_name:<24} | "
            f"{stage_label:<22} | "
            f"{status:<13} | "
            f"{started:<10} | "
            f"{completed:<10}"
        )
    print('-' * len(header))


def display_reservation_details(data):
    res = data['reservation']
    status = VALUE_LABELS.get(res.get('status'), res.get('status', ''))
    print(
        f"\nRESUMEN RESERVA #{res['reservation_id']} | "
        f"Fecha: {res['reservation_date']} | "
        f"Pasajeros: {res['number_of_people']} | "
        f"Total: {_format_money(res['total_amount'])} | "
        f"Estado: {status}"
    )
    display_passengers_table(data['passengers'])
    display_reservation_itinerary_table(data['itinerary'])
    display_progress_table(data['progress'])


def display_progress_history(data, detailed=False):
    show_header(f"HISTORIAL DE SEGUIMIENTO | RESERVA #{data['reservation_id']}")
    print(f"Pasajero     : {data['passenger_name']}")
    print(f"Etapa        : {data['visit_order']}. {data['destination_name']}")
    print(f"Estado actual: {VALUE_LABELS.get(data['current_status'], data['current_status'])}")
    if not data['events']:
        print('\nTodavía no hay registros históricos para esta etapa.')
        return
    if detailed:
        header = f"{'#':<3} | {'Fecha y Hora':<19} | {'Transición':<28} | {'Responsable':<20} | {'Observación':<25}"
    else:
        header = f"{'#':<3} | {'Fecha y Hora':<19} | {'Transición':<28}"
    print('\n' + '-' * len(header))
    print(header)
    print('-' * len(header))
    for number, event in enumerate(data['events'], start=1):
        current = VALUE_LABELS.get(event['new_status'], event['new_status'])
        previous = event['previous_status']
        action = f"{VALUE_LABELS.get(previous, previous)} -> {current}" if previous else current
        timestamp = str(event['changed_at'])[:19]
        if detailed:
            first = event.get('responsible_first_name')
            last = event.get('responsible_last_name')
            responsible = f'{first} {last}'[:20] if first else 'Sistema'
            notes = str(event.get('notes') or '-')[:25]
            print(f"{number:<3} | {timestamp:<19} | {action[:28]:<28} | {responsible:<20} | {notes:<25}")
        else:
            print(f"{number:<3} | {timestamp:<19} | {action[:28]:<28}")
    print('-' * len(header))