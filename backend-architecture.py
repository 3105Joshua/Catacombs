# Backend Architecture - FastAPI + PostgreSQL

# requirements.txt
"""
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
alembic==1.12.1
pydantic==2.5.0
python-jose==3.3.0
passlib==1.7.4
bcrypt==4.0.1
celery==5.3.4
redis==5.0.1
python-multipart==0.0.6
"""

# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth, tasks, cats, battles, users
from app.core.config import settings
from app.db.database import engine, Base

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Life Gamification API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(cats.router, prefix="/api/cats", tags=["cats"])
app.include_router(battles.router, prefix="/api/battles", tags=["battles"])

@app.get("/")
def read_root():
    return {"message": "Life Gamification API"}

# app/models/user.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import relationship
from app.db.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    tasks = relationship("Task", back_populates="owner")
    cats = relationship("Cat", back_populates="owner")
    battle_results = relationship("BattleResult", back_populates="user")

# app/models/task.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Date, Text
from sqlalchemy.orm import relationship
from app.db.database import Base

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text)
    prefix_tag = Column(String)  # e.g., "Food:", "Career:", "470:"
    due_date = Column(Date)
    point_value = Column(Integer)  # 1-5 difficulty scale
    is_completed = Column(Boolean, default=False)
    task_type = Column(String)  # "daily", "weekly", "monthly", "long_term"
    created_at = Column(DateTime)
    completed_at = Column(DateTime, nullable=True)
    
    user_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="tasks")

# app/models/cat.py
from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from app.db.database import Base

class Cat(Base):
    __tablename__ = "cats"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    cat_class = Column(String)  # "mage", "healer", "warrior", "assassin"
    level = Column(Integer, default=1)
    experience = Column(Integer, default=0)
    rarity = Column(String)  # "common", "uncommon", "rare", "legendary", "meow"
    
    # Stats
    health = Column(Integer, default=100)
    max_health = Column(Integer, default=100)
    mp = Column(Integer, default=50)
    max_mp = Column(Integer, default=50)
    physical_attack = Column(Integer, default=10)
    magic_attack = Column(Integer, default=10)
    speed = Column(Integer, default=10)
    luck = Column(Integer, default=10)
    physical_resistance = Column(Integer, default=0)
    magic_resistance = Column(Integer, default=0)
    
    # Equipment and abilities
    equipment = Column(JSON, default=dict)  # Store equipped items
    abilities = Column(JSON, default=list)  # Store learned abilities
    
    is_in_party = Column(Boolean, default=False)
    party_position = Column(Integer, nullable=True)  # 0-5 for front/back row
    
    user_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="cats")

# app/models/battle.py
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON, Boolean
from sqlalchemy.orm import relationship
from app.db.database import Base

class BattleResult(Base):
    __tablename__ = "battle_results"
    
    id = Column(Integer, primary_key=True, index=True)
    dungeon_level = Column(Integer)
    battle_date = Column(DateTime)
    victory = Column(Boolean)
    
    # Battle data
    party_data = Column(JSON)  # Snapshot of cats used in battle
    enemy_data = Column(JSON)  # Enemy team composition
    battle_log = Column(JSON)  # Turn-by-turn battle summary
    
    # Rewards
    experience_gained = Column(Integer, default=0)
    currency_gained = Column(Integer, default=0)
    items_dropped = Column(JSON, default=list)
    
    # Buffs applied
    task_buffs = Column(JSON, default=dict)
    
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User", back_populates="battle_results")

class DungeonProgress(Base):
    __tablename__ = "dungeon_progress"
    
    id = Column(Integer, primary_key=True, index=True)
    current_level = Column(Integer, default=1)
    highest_level = Column(Integer, default=1)
    total_victories = Column(Integer, default=0)
    hall_of_fame = Column(Boolean, default=False)
    
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)

# app/schemas/task.py
from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    prefix_tag: Optional[str] = None
    due_date: Optional[date] = None
    point_value: int = 1  # 1-5 scale
    task_type: str = "daily"  # daily, weekly, monthly, long_term

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    prefix_tag: Optional[str] = None
    due_date: Optional[date] = None
    point_value: Optional[int] = None
    is_completed: Optional[bool] = None

class Task(TaskBase):
    id: int
    is_completed: bool
    created_at: datetime
    completed_at: Optional[datetime] = None
    user_id: int
    
    class Config:
        from_attributes = True

# app/schemas/cat.py
from pydantic import BaseModel
from typing import Optional, Dict, List

class CatBase(BaseModel):
    name: str
    cat_class: str  # mage, healer, warrior, assassin
    rarity: str = "common"

class CatCreate(CatBase):
    pass

class CatStats(BaseModel):
    health: int
    max_health: int
    mp: int
    max_mp: int
    physical_attack: int
    magic_attack: int
    speed: int
    luck: int
    physical_resistance: int
    magic_resistance: int

class Cat(CatBase):
    id: int
    level: int
    experience: int
    health: int
    max_health: int
    mp: int
    max_mp: int
    physical_attack: int
    magic_attack: int
    speed: int
    luck: int
    physical_resistance: int
    magic_resistance: int
    equipment: Dict
    abilities: List
    is_in_party: bool
    party_position: Optional[int] = None
    user_id: int
    
    class Config:
        from_attributes = True

# app/api/routes/tasks.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.db.database import get_db
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate, Task as TaskSchema
from app.core.auth import get_current_user
from app.models.user import User

router = APIRouter()

@router.post("/", response_model=TaskSchema)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_task = Task(**task.dict(), user_id=current_user.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@router.get("/", response_model=List[TaskSchema])
def get_tasks(
    skip: int = 0,
    limit: int = 100,
    task_type: Optional[str] = None,
    prefix_tag: Optional[str] = None,
    due_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Task).filter(Task.user_id == current_user.id)
    
    if task_type:
        query = query.filter(Task.task_type == task_type)
    if prefix_tag:
        query = query.filter(Task.prefix_tag == prefix_tag)
    if due_date:
        query = query.filter(Task.due_date == due_date)
    
    return query.offset(skip).limit(limit).all()

@router.put("/{task_id}", response_model=TaskSchema)
def update_task(
    task_id: int,
    task_update: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = db.query(Task).filter(
        Task.id == task_id, 
        Task.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    for field, value in task_update.dict(exclude_unset=True).items():
        setattr(task, field, value)
    
    db.commit()
    db.refresh(task)
    return task

# app/services/battle_service.py
from typing import List, Dict, Any
from app.models.cat import Cat
from app.models.task import Task
from app.models.battle import BattleResult, DungeonProgress
from app.schemas.cat import CatStats
import random
import math

class BattleService:
    def __init__(self):
        self.base_enemy_stats = {
            "health": 80,
            "physical_attack": 12,
            "magic_attack": 8,
            "speed": 8,
            "physical_resistance": 0,
            "magic_resistance": 0
        }
    
    def calculate_task_buffs(self, completed_tasks: List[Task]) -> Dict[str, float]:
        """Calculate buffs based on completed tasks"""
        total_points = sum(task.point_value for task in completed_tasks)
        task_count = len(completed_tasks)
        
        # Base buff calculation
        attack_buff = min(1.0 + (total_points * 0.1), 2.5)  # Max 150% attack boost
        health_buff = min(1.0 + (task_count * 0.05), 2.0)   # Max 100% health boost
        speed_buff = min(1.0 + (total_points * 0.05), 1.5)  # Max 50% speed boost
        
        return {
            "attack_multiplier": attack_buff,
            "health_multiplier": health_buff,
            "speed_multiplier": speed_buff
        }
    
    def generate_enemy_team(self, level: int) -> List[Dict[str, Any]]:
        """Generate enemy team based on dungeon level"""
        enemy_count = min(3 + (level // 20), 6)  # Scale enemy count
        level_multiplier = 1 + (level * 0.15)    # Scale enemy strength
        
        enemies = []
        for i in range(enemy_count):
            enemy = {
                "name": f"Shadow Beast {i+1}",
                "level": level,
                "health": int(self.base_enemy_stats["health"] * level_multiplier),
                "max_health": int(self.base_enemy_stats["health"] * level_multiplier),
                "physical_attack": int(self.base_enemy_stats["physical_attack"] * level_multiplier),
                "magic_attack": int(self.base_enemy_stats["magic_attack"] * level_multiplier),
                "speed": int(self.base_enemy_stats["speed"] * level_multiplier),
                "physical_resistance": self.base_enemy_stats["physical_resistance"],
                "magic_resistance": self.base_enemy_stats["magic_resistance"]
            }
            enemies.append(enemy)
        
        return enemies
    
    def simulate_battle(
        self, 
        cat_party: List[Cat], 
        enemies: List[Dict[str, Any]], 
        buffs: Dict[str, float]
    ) -> Dict[str, Any]:
        """Simulate battle between cat party and enemies"""
        
        # Apply buffs to cats
        buffed_cats = []
        for cat in cat_party:
            buffed_cat = {
                "id": cat.id,
                "name": cat.name,
                "health": int(cat.health * buffs["health_multiplier"]),
                "max_health": int(cat.max_health * buffs["health_multiplier"]),
                "mp": cat.mp,
                "max_mp": cat.max_mp,
                "physical_attack": int(cat.physical_attack * buffs["attack_multiplier"]),
                "magic_attack": int(cat.magic_attack * buffs["attack_multiplier"]),
                "speed": int(cat.speed * buffs["speed_multiplier"]),
                "physical_resistance": cat.physical_resistance,
                "magic_resistance": cat.magic_resistance,
                "cat_class": cat.cat_class
            }
            buffed_cats.append(buffed_cat)
        
        # Simple battle simulation (placeholder for complex battle logic)
        cat_total_power = sum(c["physical_attack"] + c["magic_attack"] for c in buffed_cats)
        enemy_total_power = sum(e["physical_attack"] + e["magic_attack"] for e in enemies)
        
        # Add some randomness
        cat_roll = random.uniform(0.8, 1.2) * cat_total_power
        enemy_roll = random.uniform(0.8, 1.2) * enemy_total_power
        
        victory = cat_roll > enemy_roll
        
        # Calculate rewards
        base_exp = len(enemies) * 10
        base_currency = len(enemies) * 5
        
        experience_gained = int(base_exp * (1.2 if victory else 0.5))
        currency_gained = int(base_currency * (1.5 if victory else 0.3))
        
        return {
            "victory": victory,
            "experience_gained": experience_gained,
            "currency_gained": currency_gained,
            "battle_summary": f"{'Victory!' if victory else 'Defeat!'} Cat power: {cat_roll:.0f}, Enemy power: {enemy_roll:.0f}"
        }

# app/services/task_service.py
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime
from app.models.task import Task
from app.models.user import User

class TaskService:
    @staticmethod
    def get_daily_completed_tasks(db: Session, user_id: int, target_date: date = None) -> List[Task]:
        """Get completed tasks for a specific day"""
        if not target_date:
            target_date = date.today()
        
        return db.query(Task).filter(
            Task.user_id == user_id,
            Task.is_completed == True,
            Task.due_date == target_date
        ).all()
    
    @staticmethod
    def calculate_daily_score(completed_tasks: List[Task]) -> int:
        """Calculate daily productivity score"""
        return sum(task.point_value for task in completed_tasks)

# app/core/auth.py (Basic JWT implementation)
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(security), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token.credentials, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

# app/tasks/celery_app.py (Background task processing)
from celery import Celery
from datetime import date
from app.db.database import SessionLocal
from app.services.battle_service import BattleService
from app.services.task_service import TaskService
from app.models.user import User
from app.models.cat import Cat

celery_app = Celery("life_gamification")

@celery_app.task
def process_nightly_battles():
    """Process battles for all users"""
    db = SessionLocal()
    battle_service = BattleService()
    
    try:
        users = db.query(User).filter(User.is_active == True).all()
        
        for user in users:
            # Get user's completed tasks for today
            completed_tasks = TaskService.get_daily_completed_tasks(db, user.id)
            
            # Get user's active cat party
            cat_party = db.query(Cat).filter(
                Cat.user_id == user.id,
                Cat.is_in_party == True
            ).all()
            
            if not cat_party:
                continue  # Skip if no cats in party
            
            # Calculate buffs and run battle
            buffs = battle_service.calculate_task_buffs(completed_tasks)
            # ... rest of battle processing logic
            
    finally:
        db.close()
