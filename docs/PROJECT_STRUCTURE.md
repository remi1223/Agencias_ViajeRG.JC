# Organización y carga de datos

## Capas

`dominio`: trece clases del UML separadas en archivos Python en inglés, mapeador SQL/objeto (`mapping.py`) y validadores puros (`rules.py`). Los servicios crean y modifican instancias de dominio, y los DAO las recuperan y guardan.

`persistencia`: conexión SQLite/MySQL, sesión transaccional, creación de esquema, semillas y DAO específicos por entidad.

`servicios`: autenticación, catálogo, preparación de paquetes, reservas y pago de demostración. La creación de reservas, su cancelación y los cambios de progreso con su historial se ejecutan en transacciones completas.

`menus`: entrada/salida en español, acciones separadas de Administrador y Cliente.

## Inicialización

1. `create_tables()` verifica el modelo de las 13 tablas.
2. `seed_reference_data()` crea países, tipos de transporte y estados de viaje permitidos.
3. `prepare_initial_admin()` solicita una cuenta de administrador inicial si no existe.
4. `seed_demo_data()` comprueba y completa los registros ficticios automáticamente en cada inicio.
5. `main()` presenta el menú público y redirige a los menús según el rol autenticado.

Las semillas se identifican por sus cuentas, paquetes y documentos de ejemplo para evitar duplicados. Al actualizar una base existente, el historial registra el estado observado de cada progreso sin inventar transiciones anteriores.

## Variables

`DB_ENGINE=sqlite` para uso local. `DB_ENGINE=mysql` para el servidor MySQL ya creado.

`DB_NAME` define la ruta del archivo SQLite o el nombre del esquema MySQL.

La semilla de demostración se verifica siempre al iniciar; si ya está completa, no duplica los registros y muestra un mensaje.

El simulador de pagos está habilitado de forma fija y acepta únicamente la referencia `DEMO-OK`.
