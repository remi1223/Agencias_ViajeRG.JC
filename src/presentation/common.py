from datetime import date

from complementos.plugins import clean_screen, pause_and_clean


def cabecera(title):
    clean_screen()
    print('\n'+'='*63)
    print(f'  VIAJES AVENTURA | {title}')
    print('='*63)


def mostrar_registros(rows):
    if not rows:
        print('No hay registros disponibles.')
        return
    for row in rows:
        print(' | '.join(f'{k}: {v}' for k,v in row.items()))


def solicitar(text, empty=False):
    value=input(text).strip()
    if not value and not empty:
        raise ValueError('Este campo es obligatorio.')
    return value


def ejecutar(func):
    try:
        func()
    except (ValueError,PermissionError,RuntimeError) as error:
        print(f'Operación no realizada: {error}')
    except KeyboardInterrupt:
        print('\nOperación interrumpida.')
    pause_and_clean()
