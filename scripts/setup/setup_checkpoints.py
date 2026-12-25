"""Every table of LabPilot in the database of DATABASE_URL: the works with their files
and chunks, the saved results, and the chats. Run it once for a new database, and again
after an update that brings a table: it only adds what is missing.
"""

from dotenv import load_dotenv

from labpilot.api.checkpoints import lock_tables, open_saver
from labpilot.store import connect, create_schema

load_dotenv()

with connect(autocommit=True) as conn:
    create_schema(conn)
    open_saver(conn).setup()
    lock_tables(conn)

print("all tables are ready")
