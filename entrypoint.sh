#!/bin/bash
set -e

# Check if the database exists
if [ ! -f "data/universe.db" ]; then
    echo "Database not found. Initializing..."
    python init_db.py
else
    echo "Database found. Skipping initialization."
    # Optional: Run migrations here if you had a migration system (e.g., alembic)
    # python update_db_schema.py 
fi

# Run the command passed to docker run (CMD)
exec "$@"
