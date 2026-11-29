from getpass import getpass


def leer_clave(prompt='Contraseña: '):
    try:
        return getpass(prompt)
    except (EOFError,KeyboardInterrupt):
        raise
