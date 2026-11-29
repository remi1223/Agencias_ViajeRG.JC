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
| `passenger_progress` | Estado de cada pasajero en cada etapa histórica del viaje |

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

Las cardinalidades del diagrama describen el negocio. Los mínimos `1..*` para una reserva y sus pasajeros, o un paquete y sus destinos, se garantizan con validaciones de los servicios y las operaciones transaccionales, no solamente con claves foráneas.

## Correspondencia con los BPMN

**BPMN 1 — Gestión de Destinos:** el administrador escoge registrar, modificar, consultar o desactivar. La clase `CatalogoService` valida la información y aplica los cambios. El retiro utiliza `is_active=0` para conservar historial.

**BPMN 2 — Preparación de Paquetes:** el menú `preparar_paquete` presenta tres páginas sucesivas. Primero recopila datos generales; después destinos, orden de visita y transporte; por último fechas y cupos. `PaquetesService.crear_paquete` revalida todo y escribe paquete, etapas y salida en una sola transacción.

**BPMN 3 — Reservas y Seguimiento:** el cliente se autentica y selecciona una salida. El sistema comprueba datos, valida el pago de prueba y descontará cupos únicamente si siguen disponibles. Al guardar, crea reserva, pasajeros, instantánea del itinerario y progresos iniciales en una transacción. El administrador actualiza el progreso cuando corresponde.

**UML de casos de uso:** `autenticar` es el mecanismo común de login. Después, la propiedad `role` permite acceder al menú de administrador o cliente; las operaciones sensibles vuelven a comprobar esos permisos en el servicio.

## Restricciones importantes

- `UNIQUE(package_id, visit_order)` impide repetir posiciones del itinerario.
- `UNIQUE(package_id, destination_id)` impide repetir un destino en el mismo paquete.
- `UNIQUE(reservation_id, document_number)` impide duplicar documentos dentro de una reserva.
- `UNIQUE(reservation_id, visit_order)` impide repetir una etapa histórica.
- `UNIQUE(reservation_passenger_id, itinerary_id)` impide duplicar progresos para la misma etapa.
- Una reserva puede tener múltiples pasajeros y etapas. El servicio inserta el producto cartesiano correspondiente en los progresos, asociado a la misma reserva.
- El precio cobrado por reserva es `package_departures.price × number_of_people` y se conserva en `reservations.total_amount`.
- `reservation_itinerary.agreed_cost` conserva el costo base del destino por persona en el momento de la reserva; el importe total contratado puede incluir el precio base del paquete.
