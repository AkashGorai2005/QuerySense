
from sqlalchemy import text
from app import create_app

app = create_app()
repo = app.extensions["ticket_repository"]

if type(repo).__name__ != "SupabaseRepository":
    raise SystemExit("ERROR: Supabase storage is not active.")

ticket_id = 3

with repo.engine.connect() as connection:

    # Check current ticket status
    ticket = connection.execute(
        text("""
            SELECT id, status, final_category
            FROM public.tickets
            WHERE id = :ticket_id
        """),
        {"ticket_id": ticket_id}
    ).mappings().first()

    # Check administrator change history
    history = connection.execute(
        text("""
            SELECT old_status, new_status, changed_at
            FROM public.ticket_history
            WHERE ticket_id = :ticket_id
            ORDER BY changed_at DESC, id DESC
        """),
        {"ticket_id": ticket_id}
    ).mappings().all()

print("\n--- TICKET STATUS ---")

if ticket:
    print("Ticket ID:", ticket["id"])
    print("Current status:", ticket["status"])
    print("Final category:", ticket["final_category"])
else:
    print("Ticket not found!")

print("\n--- TICKET HISTORY ---")

if history:
    for record in history:
        print("Previous status:", record["old_status"])
        print("New status:", record["new_status"])
        print("Changed at:", record["changed_at"])
        print("---")
else:
    print("No ticket history recorded.")
