import subprocess


BACKEND_CHECK = """
from sqlalchemy import text
from src.db.session import engine

with engine.connect() as connection:
    print(connection.scalar(text("SELECT 1")))
"""


def main():
    print("проверяем подключение к базе из контейнера postgres", flush=True)
    subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "chem_user",
         "-d", "chem_database", "-c", "SELECT 1"],
        check=True,
    )

    print("проверяем подключение к базе из контейнера backend", flush=True)
    subprocess.run(
        ["docker", "compose", "exec", "-T", "backend", "python", "-c", BACKEND_CHECK],
        check=True,
    )


if __name__ == "__main__":
    main()
