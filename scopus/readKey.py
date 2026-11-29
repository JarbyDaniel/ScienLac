"""Lee las credenciales de Scopus.

Las credenciales se pueden proporcionar con las variables de entorno
SCOPUS_API_KEY y SCOPUS_INST_TOKEN, o en scopus/key.txt (primera línea:
CLAVE API, segunda línea: TOKEN INSTITUCIONAL).
"""

import os


def read_key():
    api_key = os.getenv("SCOPUS_API_KEY")
    inst_token = os.getenv("SCOPUS_INST_TOKEN")

    if api_key and inst_token:
        return api_key, inst_token

    with open("scopus/key.txt", encoding="utf-8") as key:
        lines = [line.rstrip() for line in key]

    return lines[0], lines[1]
