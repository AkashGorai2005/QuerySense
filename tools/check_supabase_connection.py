
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise SystemExit("DATABASE_URL is missing from .env")

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 10}
)

with engine.connect() as connection:
    result = connection.execute(text("""
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_name IN (
            'users',
            'tickets',
            'predictions',
            'ticket_history'
        )
    """))

    count = result.scalar_one()
    print("Successfully connected to Supabase!")
    print(f"QuerySense tables found: {count}/4")

engine.dispose()
