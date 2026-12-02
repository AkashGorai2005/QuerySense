
from sqlalchemy import text
from app import create_app

app = create_app()
repo = app.extensions["ticket_repository"]

with repo.engine.connect() as connection:
    ticket = connection.execute(
        text("""
            SELECT
                t.id,
                t.subject,
                t.status,
                p.predicted_category,
                p.model_version
            FROM public.tickets AS t
            JOIN public.predictions AS p
                ON p.ticket_id = t.id
            WHERE t.id = :ticket_id
        """),
        {"ticket_id": 3}
    ).mappings().first()

if ticket:
    print("SUCCESS: Ticket exists in Supabase!")
    print("Ticket ID:", ticket["id"])
    print("Subject:", ticket["subject"])
    print("Status:", ticket["status"])
    print("Category:", ticket["predicted_category"])
    print("Model:", ticket["model_version"])
else:
    print("FAILED: Ticket not found.")
