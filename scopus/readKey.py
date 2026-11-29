"""Read the Scopus credentials.

The credentials can be provided with the SCOPUS_API_KEY and
SCOPUS_INST_TOKEN environment variables, or in scopus/key.txt (first line:
API KEY, second line: INST TOKEN).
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
