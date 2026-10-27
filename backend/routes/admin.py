from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from database import engine, Base, get_db
from core.config import settings
import models # ensure tables are registered to Base
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/reset-db")
def reset_database(db: Session = Depends(get_db)):
    if not settings.DEBUG:
        logger.warning("Attempt to reset DB in production!")
        raise HTTPException(status_code=403, detail="Reset is disabled in production")
    
    try:
        logger.info("Dropping all tables...")
        Base.metadata.drop_all(bind=engine)
        logger.info("Recreating all tables...")
        Base.metadata.create_all(bind=engine)
        return {"message": "Database completely reset. All data is cleared.", "status": "success"}
    except Exception as e:
        logger.error(f"Failed to reset DB: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to reset database")
