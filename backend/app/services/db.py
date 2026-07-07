from prisma import Prisma
import logging

logger = logging.getLogger("scraper_ai")

# Instantiate global Prisma client
db = Prisma()

async def connect_db():
    """Establish database connection if not already connected."""
    if not db.is_connected():
        try:
            await db.connect()
            logger.info("Successfully connected to PostgreSQL via Prisma Client.")
        except Exception as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            raise e

async def disconnect_db():
    """Disconnect from database if connected."""
    if db.is_connected():
        try:
            await db.disconnect()
            logger.info("Successfully disconnected from PostgreSQL.")
        except Exception as e:
            logger.error(f"Error disconnecting from database: {str(e)}")
