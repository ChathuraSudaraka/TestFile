from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .models import Base

from core import config
from functions.logger import Logger


class DatabaseManager:
    def __init__(self, database: str, logger: Logger):
        self.engine = create_async_engine(f"sqlite+aiosqlite:///{database}", echo=False)
        self.logger = logger
        self.session_factory = sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def create_models(self):
        """Create all tables defined in models."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.logger.log(
            message="Database models created successfully",
            severity="info"
        )

    async def get_session(self) -> AsyncSession:
        """Provide an async session for database operations."""
        async_session = self.session_factory()
        try:
            yield async_session
        except Exception as e:
            await async_session.rollback()
            # Use the custom logger's log method
            self.logger.log(
                message=f"Database error occurred: {e}",
                severity="error",
                meta_data={"exception": str(e)}
            )
            raise
        finally:
            await async_session.close()


# Singleton instance of DatabaseManager
logger = Logger(config)
db_manager = DatabaseManager(config.DATABASE, logger)

# Dependency function
async def get_db_session() -> AsyncSession:
    async for session in db_manager.get_session():
        yield session

# Export the dependency
db_dependency = get_db_session