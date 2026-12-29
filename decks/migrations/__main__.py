from pathlib import Path

from alembic import command
from alembic.config import Config

# Upgrade the database to the newest schema: ``python -m decks.migrations``.
config = Config()
config.set_main_option("script_location", str(Path(__file__).parent))
command.upgrade(config, "head")
