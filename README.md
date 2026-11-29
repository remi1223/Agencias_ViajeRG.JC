# Viajes Aventura — Sistema de Gestión Turística

Proyecto académico de Python para la administración de destinos, preparación de paquetes, salidas programadas, reservas de clientes y seguimiento del viaje. Se actualizó tomando como guía la organización del proyecto anterior EcoTech, pero manteniendo los procesos y entidades propios de Viajes Aventura.

## Estructura del proyecto

```text
Agencias_Viajes_Actualizado/
├── .env.example
├── README.md
├── requirements.txt
├── docs/
│   ├── Diagramas/
│   │   ├── Viajes_Aventura_6_Diagramas_Actualizados.draw
│   │   └── anteriores/
│   ├── MODELO_Y_FLUJOS.md
│   └── REQUERIMIENTOS_AGENCIA.docx
├── src/
│   ├── main.py
│   ├── init_db.py
│   ├── dominio/
│   ├── persistencia/
│   ├── servicios/
│   ├── presentation/
│   └── complementos/
└── tests/
```

## Instalación

Requiere **Python 3.10 o superior**.

1. Extrae el ZIP y abre una terminal en `Agencias_Viajes_Actualizado`.
2. Crea un entorno virtual y actívalo.
3. Instala las dependencias: `pip install -r requirements.txt`.
4. Copia `.env.example` a `.env` y deja `DB_ENGINE=sqlite` para empezar sin servidor externo.
5. Ejecuta `python src/main.py`.

Ejemplo de comandos para Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python src/main.py
```

En el primer inicio el sistema pedirá crear un administrador con contraseña propia; **no hay una cuenta administrativa ni contraseña predeterminada**. Desde la pantalla principal se pueden registrar clientes.

Si usas MySQL, prepara una base vacía y cambia las variables `DB_ENGINE`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` y `DB_NAME` en `.env`. El script `src/init_db.py` crea las tablas compatibles con SQLite y MySQL. Los tipos `VARCHAR2` y `NUMBER` del dibujo son una representación conceptual de Oracle; el programa usa tipos equivalentes `VARCHAR`, `DECIMAL` e `INTEGER` para los motores admitidos.

## Funcionalidades

| Módulo | Operaciones principales |
|---|---|
| Usuarios | Registro de clientes, login, administrador inicial y control de permisos |
| Países y destinos | Alta de países; alta, listado, actualización y retiro lógico de destinos |
| Paquetes | Formulario de tres páginas, validación de al menos dos destinos, orden de visita y tipos de transporte |
| Salidas | Fechas, precio por persona, cupos separados y estado del viaje |
| Reservas | Validación de datos, simulación de pago, verificación de cupos y creación transaccional |
| Pasajeros | Identificación de cada pasajero en una reserva |
| Itinerario | Copia de los destinos y transportes contratados en el momento de reservar |
| Seguimiento | Progreso por pasajero y etapa, con fechas y responsable |

## Pago de demostración

En la pantalla de reserva se solicita una referencia de **pago simulado**. Introduce `DEMO-OK` para aprobar la validación de prueba. Ninguna operación cobra dinero real ni se comunica con una pasarela de pago. Cualquier otro texto se considera rechazado. Este módulo es exclusivamente académico y **debe reemplazarse por una integración validada en servidor antes de usar el sistema comercialmente**.

## Seguridad y persistencia

- Las contraseñas se protegen con `hashlib.scrypt`, sal aleatoria por usuario y comparación de tiempo constante.
- Las consultas utilizan parámetros, no concatenación de entradas del usuario.
- Los servicios comprueban sesiones y roles antes de las acciones administrativas.
- Las reservas comprueban y descuentan cupos dentro de una misma transacción; si falla cualquier paso, se revierte la operación.
- Una cancelación antes de iniciar la salida devuelve los cupos.
- Los destinos con historial se desactivan sin borrar las relaciones antiguas.
- La estructura evita duplicados en pasajeros, destinos de paquete y orden de visita.

## Base de datos y diagramas

El diseño vigente tiene **12 tablas** y sus relaciones están documentadas en `docs/MODELO_Y_FLUJOS.md` y `docs/Diagramas/Viajes_Aventura_6_Diagramas_Actualizados.draw`. El archivo `.draw` abre directamente en **draw.io / diagrams.net** y contiene 6 páginas: base de datos, clases, tres BPMN y casos de uso. Los cuatro diagramas de comportamiento están en español; los nombres de tablas y clases se conservaron en inglés.

Si posees una base SQLite antigua con la versión de 8 tablas, **respáldala** antes de iniciar el nuevo programa. El sistema detecta la estructura antigua y muestra un error claro sin borrarla. Para ejecutar la versión nueva en paralelo, configura `DB_NAME=viajes_aventura_v2.db` en `.env`.

## Pruebas

Con `pytest` instalado:

```powershell
python -m pytest -q
```

Las pruebas automatizadas cubren creación de cuentas, autorización, creación de paquetes y salidas, rechazo de pagos, cupos, pasajeros, copia del itinerario, seguimiento y cancelaciones. Se ejecutaron con SQLite; **la conexión a MySQL no se comprobó contra un servidor real**.

## Consideraciones

El proceso BPMN de reserva incluye seguimiento del viaje, pero el administrador lo actualiza después de la confirmación, cuando realmente se van completando etapas. La validación del pago es una simulación académica. Para producción faltarían una pasarela certificada, gestión de sesiones del lado servidor, auditoría y pruebas adicionales de seguridad.
