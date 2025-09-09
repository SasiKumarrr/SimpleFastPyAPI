from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db, engine
from app.models import User, Base
from app.schema import UserCreate, UserUpdate
import time
from datetime import datetime
import os



app = FastAPI(
    title="Simple FastAPI",
    description="A simple REST API with health checks",
    version="1.0.0"
)

# Database initialization
@app.on_event("startup")
def create_tables():
    """Create database tables on startup"""
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created successfully")
    except Exception as e:
        print(f"❌ Error creating database tables: {e}")

# Health Check Endpoints
@app.get("/health")
@app.get("/healthcheck")
def health_check():
    """
    Basic health check endpoint - returns 200 if service is running
    Used by load balancers and orchestrators for basic liveness checks
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "simple-fastapi"
    }

@app.get("/health/ready")
@app.get("/ready")
def readiness_check():
    """
    Readiness check - verifies service can handle requests
    Checks database connectivity and other critical dependencies
    """
    start_time = time.time()
    
    try:
        # Test database connectivity without dependency injection
        # This avoids issues if database doesn't exist yet
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        db_status = "healthy"
        db_response_time = round((time.time() - start_time) * 1000, 2)
        
        # Check if tables exist
        try:
            with engine.connect() as connection:
                result = connection.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='users'"))
                tables_exist = result.fetchone() is not None
        except:
            tables_exist = False
            
    except Exception as e:
        db_status = "unhealthy"
        db_response_time = round((time.time() - start_time) * 1000, 2)
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "service": "simple-fastapi",
            "checks": {
                "database": {
                    "status": db_status,
                    "response_time_ms": db_response_time,
                    "error": str(e),
                    "tables_exist": False
                }
            }
        }, 503
    
    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "simple-fastapi",
        "checks": {
            "database": {
                "status": db_status,
                "response_time_ms": db_response_time,
                "tables_exist": tables_exist
            }
        }
    }

@app.get("/health/live")
@app.get("/live")
def liveness_check():
    """
    Liveness check - indicates if the service should be restarted
    Should only fail if the service is in an unrecoverable state
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "simple-fastapi"
    }

# User Management Endpoints
@app.get("/users/")
def get_all_users(db: Session = Depends(get_db)):
    return db.query(User).all()

@app.get("/users/{user_id}")
def get_user_by_email(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        return user
    raise HTTPException(status_code=404, detail="User not found")


@app.post("/users/")
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(name=user.name, email=user.email, password=user.password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.put("/users/{user_id}")
def update_user_by_email(user_id: int, user: UserUpdate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    db_user.name = user.name
    db_user.email = user.email
    db.commit()
    return {"message": "User updated successfully"}

@app.delete("/users/{user_id}")
def delete_user_by_email(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(db_user)
    db.commit()
    return {"message": "User deleted successfully"}
