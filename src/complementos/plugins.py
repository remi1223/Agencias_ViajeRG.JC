import os
import sys


def clean_screen():
    if sys.stdout.isatty():
        os.system('cls' if os.name == 'nt' else 'clear')


def pause_and_clean():
    while True:
        try:
            value = input('\nPresione Enter para continuar...')
        except (EOFError, KeyboardInterrupt):
            break
        if not value.strip():
            break
        print('Presione únicamente Enter para continuar.')
    clean_screen()
