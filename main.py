from typing import Optional, Dict
import sqlite3

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

# -----------------------------
# 1. Pydantic Data Models
# -----------------------------

class Character(BaseModel):
    """Base model for a Game Character."""
    name: str
    class_type: str
    health_points: int
    experience_points: int = 0


class CharacterUpdate(BaseModel):
    """Model for updating character stats (all fields are optional)."""
    name: Optional[str] = None
    health_points: Optional[int] = None
    experience_points: Optional[int] = None


# -----------------------------
# 2. SQLite Database Setup
# -----------------------------

DB_NAME = "characters.db"


def get_connection():
    # row_factory allows us to access columns by name if needed
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS characters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_type TEXT NOT NULL,
            health_points INTEGER NOT NULL,
            experience_points INTEGER NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


def seed_db():
    """Seed the database with initial characters if it is empty."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS count FROM characters;")
    row = cursor.fetchone()
    count = row["count"] if row else 0

    if count == 0:
        cursor.execute(
            """
            INSERT INTO characters (name, class_type, health_points, experience_points)
            VALUES (?, ?, ?, ?);
            """,
            ("Kael", "Warrior", 100, 50),
        )
        cursor.execute(
            """
            INSERT INTO characters (name, class_type, health_points, experience_points)
            VALUES (?, ?, ?, ?);
            """,
            ("Lyra", "Mage", 80, 75),
        )
        conn.commit()

    conn.close()


# -----------------------------
# 3. Data Access Helper Functions
# -----------------------------

def get_character_from_db(char_id: int) -> Optional[Dict]:
    """Retrieve a character from the SQLite database by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, class_type, health_points, experience_points FROM characters WHERE id = ?;",
        (char_id,),
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    # Note: Character model does not include id, so we do not return it
    return {
        "name": row["name"],
        "class_type": row["class_type"],
        "health_points": row["health_points"],
        "experience_points": row["experience_points"],
    }


def insert_character_into_db(data: Dict) -> Dict:
    """Insert a new character into the SQLite database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO characters (name, class_type, health_points, experience_points)
        VALUES (?, ?, ?, ?);
        """,
        (
            data["name"],
            data["class_type"],
            data["health_points"],
            data["experience_points"],
        ),
    )
    conn.commit()
    conn.close()

    # We return the same structure expected by the Character response model
    return data


def update_character_in_db(char_id: int, updates: Dict) -> Optional[Dict]:
    """Update an existing character in the SQLite database."""
    conn = get_connection()
    cursor = conn.cursor()

    # Read the current record
    cursor.execute(
        "SELECT name, class_type, health_points, experience_points FROM characters WHERE id = ?;",
        (char_id,),
    )
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return None

    current = {
        "name": row["name"],
        "class_type": row["class_type"],
        "health_points": row["health_points"],
        "experience_points": row["experience_points"],
    }

    # Apply incoming updates to the current state
    current.update(updates)

    # Persist back to the database
    cursor.execute(
        """
        UPDATE characters
        SET name = ?, class_type = ?, health_points = ?, experience_points = ?
        WHERE id = ?;
        """,
        (
            current["name"],
            current["class_type"],
            current["health_points"],
            current["experience_points"],
            char_id,
        ),
    )
    conn.commit()
    conn.close()

    return current


# -----------------------------
# 4. FastAPI App and Endpoints
# -----------------------------

app = FastAPI(title="Game Character API with SQLite")

# Initialise database and seed data on startup
init_db()
seed_db()


@app.get("/", tags=["Status"])
async def root():
    return {
        "status": "API is running. Check /docs for endpoints to interact with the game characters."
    }


# CREATE Endpoint (POST)
@app.post(
    "/characters/",
    response_model=Character,
    status_code=status.HTTP_201_CREATED,
    tags=["CRUD"],
)
async def create_character(character: Character):
    """Create a new character and store it in SQLite."""
    new_char_data = character.model_dump()
    saved = insert_character_into_db(new_char_data)
    return saved


# READ Endpoint (GET by ID)
@app.get(
    "/characters/{char_id}",
    response_model=Character,
    tags=["CRUD"],
)
async def read_character(char_id: int):
    """Retrieve a single character by their ID from SQLite."""
    char = get_character_from_db(char_id)
    if char is None:
        raise HTTPException(status_code=404, detail=f"Character ID {char_id} not found")
    return char


# UPDATE Endpoint (PUT)
@app.put(
    "/characters/{char_id}",
    response_model=Character,
    tags=["CRUD"],
)
async def update_character(char_id: int, updates: CharacterUpdate):
    """Update the stats of an existing character in SQLite."""
    update_data = updates.model_dump(exclude_unset=True)
    updated = update_character_in_db(char_id, update_data)

    if updated is None:
        raise HTTPException(status_code=404, detail=f"Character ID {char_id} not found")

    return updated
