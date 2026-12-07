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


def display_progress_history(data, detailed=False):
    print(f"\nHISTORIAL | RESERVA {data['reservation_id']}")
    print(f"Pasajero: {data['passenger_name']}")
    print(f"Etapa {data['visit_order']}: {data['destination_name']}")
    print(f"Estado actual: {VALUE_LABELS.get(data['current_status'], data['current_status'])}")
    if not data['events']:
        print('Todavía no hay registros históricos para esta etapa.')
        return
    for number, event in enumerate(data['events'], start=1):
        current = VALUE_LABELS.get(event['new_status'], event['new_status'])
        previous = event['previous_status']
        action = f"{VALUE_LABELS.get(previous, previous)} -> {current}" if previous else current
        print(f"\n{number}. {event['changed_at']}")
        print(f"   {'Cambio' if previous else 'Estado'}: {action}")
        if detailed:
            first = event['responsible_first_name']
            last = event['responsible_last_name']
            responsible = f'{first} {last}' if first else 'Sistema'
            print(f'   Responsable: {responsible}')
            if event['notes']:
                print(f"   Observación: {event['notes']}")
