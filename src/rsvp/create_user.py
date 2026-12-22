"""Usage: python -m rsvp.create_user NAME"""

import sqlite3
import sys

from .auth import create_user
from .config import load_settings
from .db import connect, init_db


def main(args: list[str]) -> int:
    if len(args) != 1 or not args[0].strip():
        print(__doc__, file=sys.stderr)
        return 2
    settings = load_settings()
    init_db(settings.database_path)
    conn = connect(settings.database_path)
    try:
        key = create_user(conn, args[0].strip(), settings.api_key_secret)
    except sqlite3.IntegrityError:
        print("This name is already taken", file=sys.stderr)
        return 1
    finally:
        conn.close()
    print(key)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
