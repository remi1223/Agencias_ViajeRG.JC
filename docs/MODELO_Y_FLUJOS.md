# Correspondencia del código con el modelo actualizado

## Entidades de la base de datos

| Entidad | Contenido principal |
|---|---|
| `users` | Cuentas y roles (`admin`, `customer`) |
| `countries` | Países de los destinos |
| `destinations` | Destinos, costo base y disponibilidad lógica |
| `transport_type` | Tipos de transporte |
| `trip_status` | Estados de viajes y etapas |
| `packages` | Producto turístico y precio base |
| `package_destinations` | Destinos, orden de visita y transporte de cada paquete |
| `package_departures` | Salidas con fechas, cupos, precio y estado independientes |
| `reservations` | Reserva de un cliente para una salida concreta |
| `reservation_passengers` | Personas que viajan en cada reserva |
| `reservation_itinerary` | Copia histórica del itinerario contratado |
| `passenger_progress` | Estado actual de cada pasajero en cada etapa del itinerario |
| `passenger_progress_history` | Cambios de estado con fecha, responsable y observación |

## Claves foráneas

| Tabla hija | Columna | Tabla padre |
|---|---|---|
| `destinations` | `country_id` | `countries` |
| `package_destinations` | `package_id` | `packages` |
| `package_destinations` | `destination_id` | `destinations` |
| `package_destinations` | `transport_type_id` | `transport_type` |
| `package_departures` | `package_id` | `packages` |
| `package_departures` | `trip_status_id` | `trip_status` |
| `reservations` | `user_id` | `users` |
| `reservations` | `departure_id` | `package_departures` |
| `reservation_passengers` | `reservation_id` | `reservations` |
| `reservation_itinerary` | `reservation_id` | `reservations` |
| `passenger_progress` | `reservation_passenger_id` | `reservation_passengers` |
| `passenger_progress` | `itinerary_id` | `reservation_itinerary` |
| `passenger_progress` | `trip_status_id` | `trip_status` |
| `passenger_progress` | `responsible_user_id` | `users` (opcional) |
| `passenger_progress_history` | `progress_id` | `passenger_progress` |
| `passenger_progress_history` | `previous_status_id` | `trip_status` (opcional) |
| `passenger_progress_history` | `new_status_id` | `trip_status` |
| `passenger_progress_history` | `responsible_user_id` | `users` (opcional) |

Las cardinalidades del diagrama describen el negocio. Los mínimos `1..*` para una reserva y sus pasajeros, o un paquete y sus destinos, se garantizan con validaciones de los servicios y las operaciones transaccionales, no solamente con claves foráneas.

## Correspondencia con los BPMN

**BPMN 1 — Gestión de Destinos:** el administrador escoge registrar, modificar, consultar o desactivar. La clase `CatalogService` valida la información y aplica los cambios. El retiro utiliza `is_active=0` para conservar historial.

**BPMN 2 — Preparación de Paquetes:** el menú `prepare_package` presenta tres páginas sucesivas. Primero recopila datos generales; después destinos, orden de visita y transporte; por último fechas y cupos. `PackageService.create_package` revalida todo y escribe paquete, etapas y salida en una sola transacción.

**BPMN 3 — Reservas y Seguimiento:** el cliente se autentica y selecciona una salida. El sistema comprueba datos, valida el pago de prueba y descontará cupos únicamente si siguen disponibles. Al guardar, crea reserva, pasajeros, instantánea del itinerario y progresos iniciales junto con su primer evento histórico en una transacción. El administrador actualiza el progreso y registra sus cambios; el cliente puede recuperar el historial de sus reservas.

**UML de casos de uso:** `authenticate` es el mecanismo común de login. Después, la propiedad `role` permite acceder al menú de administrador o cliente; las operaciones sensibles vuelven a comprobar esos permisos en el servicio.

## Restricciones importantes

- `UNIQUE(package_id, visit_order)` impide repetir posiciones del itinerario.
- `UNIQUE(package_id, destination_id)` impide repetir un destino en el mismo paquete.
- `UNIQUE(reservation_id, document_number)` impide duplicar documentos dentro de una reserva.
- `UNIQUE(reservation_id, visit_order)` impide repetir una etapa histórica.
- `UNIQUE(reservation_passenger_id, itinerary_id)` impide duplicar progresos para la misma etapa.
- Una reserva puede tener múltiples pasajeros y etapas. El servicio inserta el producto cartesiano correspondiente en los progresos, asociado a la misma reserva.
- El precio cobrado por reserva es `package_departures.price × number_of_people` y se conserva en `reservations.total_amount`.
- `reservation_itinerary.agreed_cost` conserva el costo base del destino por persona en el momento de la reserva; el importe total contratado puede incluir el precio base del paquete.

**Consulta administrativa adicional:** `ReservationService.get_passengers_by_filters()` permite filtrar por paquete, período de salida y estado general sin duplicar pasajeros.

## Implementación de las clases del UML

Las 13 clases se encuentran en `src/dominio/`, una por archivo. Sus nombres, atributos y operaciones se conservan conforme a la segunda página de `Viajes_Aventura_6_Diagramas_VFinal.draw`.

| Clases | Uso en la aplicación |
|---|---|
| `User` | Registro, inicio de sesión y validación de la sesión |
| `Country`, `Destination` | Catálogo, registro, actualización y desactivación (`retire`) |
| `TransportType`, `TripStatus` | Catálogos de transporte y estado, y control de salidas y etapas |
| `Package`, `PackageDestination` | Creación del paquete, validación de itinerarios y persistencia de destinos ordenados |
| `PackageDeparture` | Salidas y comprobación de disponibilidad con `has_availability` y `update_slots` |
| `Reservation`, `ReservationPassenger`, `ReservationItinerary` | Confirmación de reservas, pasajeros y copia del itinerario |
| `PassengerProgress`, `PassengerProgressHistory` | Cambios de etapa e historial persistente de cada actualización |

`src/dominio/mapping.py` convierte registros SQL en instancias tipadas (incluyendo fechas, montos y booleanos), y los DAO disponen de `get_model`, `list_models`, `create_model` y `update_model`. La interfaz continúa utilizando diccionarios para sus tablas de terminal, pero los servicios ejecutan las operaciones a partir de objetos de dominio. La semilla es infraestructura y puede cargar directamente datos de prueba con SQL sin sustituir las reglas de los servicios.
