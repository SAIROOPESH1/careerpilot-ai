from alembic import context
from backend.models import Base
from backend.db import engine
with engine.connect() as conn:
 context.configure(connection=conn,target_metadata=Base.metadata)
 with context.begin_transaction():
  context.run_migrations()
