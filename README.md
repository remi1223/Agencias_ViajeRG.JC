# Viajes Aventura — Sistema de Agencia de Viajes

Proyecto académico de Python organizado por capas siguiendo la base del proyecto EcoTech: dominio, persistencia con DAO, servicios de negocio y menús de terminal.

## Instalación en Windows

Requiere Python 3.10 o superior.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
notepad .env
python src/main.py
```

Antes de ejecutar, crea el archivo `.env` a partir de **uno solo** de los bloques de `.env.example` (SQLite o MySQL). No incluyas ambos motores en el mismo `.env`. En la primera ejecución, el sistema crea o verifica las tablas, carga los catálogos, solicita la creación del **administrador inicial** y carga automáticamente la semilla de demostración.

Si ya existe un administrador, el sistema conserva su cuenta y hash de contraseña. No contiene credenciales de administrador predeterminadas ni permite administrar o modificar roles desde los menús. Los registros públicos siempre reciben el rol `customer`.

## Configuración de base de datos

Como en EcoTech, el archivo `.env.example` muestra las dos alternativas. El archivo `.env` real debe contener solo los datos de conexión elegidos. Por ejemplo, con SQLite:

```dotenv
DB_ENGINE=sqlite
DB_NAME=viajes_aventura.db
```

No se necesitan variables para la semilla ni para los pagos. La semilla se comprueba automáticamente **en cada inicio** y agrega únicamente los registros ficticios que falten; si ya está completa, imprime un mensaje y no duplica registros ni vuelve a descontar cupos. Los pagos se mantienen siempre simulados mediante `DEMO-OK`; no hay integración con medios de pago reales.

Con SQLite, `DB_NAME` es el nombre o ruta del archivo de base de datos. Para MySQL, crea primero una base vacía y configura `DB_ENGINE=mysql`, `DB_NAME`, `DB_HOST`, `DB_PORT`, `DB_USER` y `DB_PASSWORD`. Los scripts SQL de apoyo están en `docs/SQL/`; son documentos de referencia y no son necesarios para arrancar `src/main.py`. MySQL requiere el servidor y credenciales correspondientes y no se ha validado en esta entrega contra un servidor real.

No se eliminan datos de una base existente. Si se encuentra un esquema incompatible, se muestra un aviso para que realices un respaldo y una migración manual.

## Estructura del proyecto

```text
src/
  main.py
  complementos/
    plugins.py
    validation.py
  dominio/
    user.py
    country.py
    destination.py
    transport_type.py
    trip_status.py
    package.py
    package_destination.py
    package_departure.py
    reservation.py
    reservation_passenger.py
    reservation_itinerary.py
    passenger_progress.py
    passenger_progress_history.py
    mapping.py
    rules.py
  persistencia/
    base_dao.py
    connection.py
    create_database.py
    seed_admin.py
    seed_database.py
    user_dao.py
    country_dao.py
    destination_dao.py
    transport_dao.py
    trip_status_dao.py
    package_dao.py
    package_destination_dao.py
    departure_dao.py
    reservation_dao.py
    passenger_dao.py
    itinerary_dao.py
    progress_dao.py
    progress_history_dao.py
  servicios/
    authentication.py
    catalog.py
    packages.py
    reservations.py
    payments.py
  menus/
    common.py
    menu_admin.py
    menu_customer.py
```

Las **13 clases del UML** están implementadas individualmente en `src/dominio/`. Los DAO convierten los registros SQL en objetos de esas clases y los servicios trabajan con sus atributos y métodos, sin reemplazar el control transaccional de la base de datos. `mapping.py` transforma fechas, montos y valores entre SQL y las entidades del dominio. `models.py` ya no se utiliza: las clases están en sus archivos correspondientes, siguiendo la organización de EcoTech.

Los **nombres de archivos, clases y funciones están en inglés**. Los menús, preguntas, errores y etiquetas visibles en terminal están en **español**. Las columnas físicas de la base de datos mantienen su nomenclatura en inglés.

## Validación de entradas

Los formularios de terminal utilizan `src/complementos/validation.py` para validar los datos **antes de guardarlos**. Al escribir un valor inválido, el sistema muestra el motivo y permite corregir ese mismo campo; se puede escribir `CANCELAR` para volver al menú.

- Nombres de personas: solo letras y separadores habituales, hasta 80 caracteres.
- Países: hasta 60 caracteres. Destinos: hasta 80. Paquetes: hasta 100. Descripciones de destinos: hasta 400.
- Correo electrónico: formato válido, máximo 150 caracteres. Contraseña: mínimo 8 caracteres, máximo 128 caracteres y 72 bytes UTF-8.
- Documentos de pasajeros: entre 4 y 30 caracteres, con al menos un número.
- Identificadores: enteros positivos y selección entre los IDs mostrados por el menú.
- Montos: hasta 10 dígitos enteros y dos decimales, sin separadores de miles, según `DECIMAL(12,2)`.
- Salidas: fechas estrictas `AAAA-MM-DD`, desde la fecha actual hasta cinco años en el futuro, duración máxima de 180 días y término nunca anterior al inicio.
- Cupos por salida: 1–1.000. Pasajeros por reserva: 1–20. Destinos por paquete: 2–20 y sin repetidos.
- Confirmaciones: únicamente `S` o `N`. El pago de pruebas sigue usando `DEMO-OK`, sin cobros reales.

Las validaciones se ejecutan en los menús y también en los servicios relevantes. Las comprobaciones de existencia de registros, roles y disponibilidad de cupos siguen protegidas en la capa de negocio y en las transacciones de base de datos. La estructura vigente contiene 13 tablas: se añadió `passenger_progress_history` sin eliminar ni alterar las 12 tablas anteriores.

## Datos de demostración

En cada inicio se comprueba la semilla y se completan, si es necesario, registros relacionados entre las 13 tablas:

| Tabla | Registros creados como mínimo en una BD vacía |
|---|---:|
| users | 10 clientes ficticios + 1 administrador creado por el usuario |
| countries | 10 |
| destinations | 10 |
| transport_type | 10 |
| trip_status | 4 |
| packages | 10 |
| package_destinations | 20 |
| package_departures | 12 |
| reservations | 13 |
| reservation_passengers | 14 |
| reservation_itinerary | 26 |
| passenger_progress | 28 |
| passenger_progress_history | 39 |

Se dejan solamente **cuatro estados** porque son los permitidos por la lógica del sistema: `Planned`, `In Progress`, `Completed` y `Cancelled`. Crear otros seis sería incoherente con las reglas del negocio.

Las cuentas ficticias tienen los correos `cliente01@viajes.cl` hasta `cliente10@viajes.cl` y la contraseña académica **`DemoCliente2026!`**. Esta contraseña es **solo para pruebas locales**, nunca para uso real. Estas direcciones son de demostración; el registro de clientes acepta también dominios válidos como `gmail.com` u `outlook.com`. Si existían cuentas de demostración con el dominio anterior, la semilla actualiza sus correos manteniendo sus reservas. El administrador inicial elige su correo y su contraseña en terminal.

La semilla incorpora además ejemplos para probar la consulta administrativa de pasajeros: un viaje histórico completado con dos pasajeros, un viaje en progreso y una reserva cancelada. Todos pertenecen al primer paquete ficticio, junto con su reserva planificada. Esto permite probar los cuatro estados con el mismo paquete, además de filtros por fechas de salida. Los casos extra tienen documentos identificadores `DEMO-REPORT-...` y no cambian los progresos existentes.

La semilla se ejecuta en cada inicio y es repetible: cuando ya existen los registros de ejemplo los reutiliza, sin volver a crear las mismas reservas ni volver a descontar cupos. Esta versión está orientada a demostraciones académicas y carga los ejemplos automáticamente; no ofrece un interruptor en `.env` para desactivarlos.

## Acciones del sistema

- Administrador: gestión de países y destinos, preparación de paquetes en tres etapas, programación de salidas, cambios de estado de las salidas, gestión de reservas y seguimiento, además de la consulta de pasajeros por paquete, fechas de salida y estado general.
- Cliente: consulta de paquetes y salidas, reservas con pasajeros, historial, seguimiento y cancelación antes del inicio.
- Autenticación compartida con contraseñas protegidas usando `scrypt`; los dos roles tienen funciones diferentes.
- Reservas transaccionales: se descuentan cupos, registran pasajeros y se conserva una copia del itinerario contratado.
- Seguimiento por pasajero y etapa, con estado actual y registro histórico de cada cambio (fecha, responsable y observación opcional).

El pago usa **una simulación** sin cargos reales: la referencia `DEMO-OK` permite confirmar una reserva. No existe integración con bancos ni pasarelas de cobro.

## Consulta administrativa de pasajeros

En **Gestionar reservas y seguimiento > 5. Consultar pasajeros con filtros**, el administrador puede escoger un paquete o todos, delimitar fechas de salida (opcionales) y filtrar por uno de cuatro estados, o consultarlos todos. Se permiten fechas históricas desde el año 2000; estas fechas de consulta no se confunden con las validaciones para crear viajes futuros.

El estado se calcula para cada pasajero según sus etapas: **Planificado** si no hay progreso; **En progreso** si existe alguna etapa iniciada o completada sin finalizar todas; **Completado** si todas están completadas; **Cancelado** si se canceló la reserva o todas sus etapas están canceladas. La fecha de salida determina el período consultado. Cada pasajero se presenta una sola vez con las etapas completadas y totales. Solo los administradores pueden ejecutar esta consulta.

## Historial de seguimiento

La tabla `passenger_progress` mantiene el **estado vigente** de cada etapa; `passenger_progress_history` conserva las transiciones con fecha/hora, estado anterior/nuevo, responsable y observación opcional. La creación de una reserva registra automáticamente el estado inicial de sus etapas. Un cambio posterior de estado y su evento histórico se guardan **en una misma transacción**; seleccionar el mismo estado no genera registros duplicados.

En **Administrador > Gestionar reservas y seguimiento > 6**, se consulta el historial detallado de una etapa. El cliente puede revisar el historial de sus propias reservas desde **Historial y seguimiento**, sin acceder a los datos de otros usuarios. Las bases anteriores incorporan una constancia del estado encontrado al habilitar el historial, sin inventar cambios anteriores.

## Diagramas

La carpeta `docs/Diagramas/` contiene el archivo `.draw` multipágina con modelo de base de datos, clases, tres BPMN y casos de uso. El archivo VFinal contiene seis páginas: modelo de BD (13 tablas), UML de clases (13 clases), tres BPMN y UML de casos de uso. Los diagramas son documentación del diseño y no ejecutan código.

## Consideraciones

El código se entrega sin comentarios `#` y sin pruebas automatizadas incluidas. La comprobación funcional se realizó con SQLite utilizando una base temporal; MySQL permanece pendiente de una prueba con servidor real. Las 13 clases de dominio se utilizan en los servicios y DAO: los objetos representan los usuarios, catálogos, paquetes, salidas, reservas, pasajeros, itinerarios, estados y eventos históricos. `Package.validate_itinerary()`, `PackageDeparture.has_availability()` y `update_slots()`, `Reservation.confirm()`, `Destination.retire()` y los métodos de `PassengerProgress` participan en operaciones funcionales. Los métodos `show_data()` permanecen disponibles para representar las entidades en texto. Los DAO concentran el acceso a tablas y los servicios mantienen las transacciones y permisos.
