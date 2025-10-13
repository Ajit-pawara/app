from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List
import uuid
from datetime import datetime, timezone
import shutil
import hashlib
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Create uploads directory if it doesn't exist
UPLOADS_DIR = ROOT_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

# Cattle breeds list (20-30 breeds: international + Indian)
CATTLE_BREEDS = [
    # International breeds
    "Holstein", "Jersey", "Angus", "Hereford", "Simmental",
    "Charolais", "Limousin", "Brahman", "Guernsey", "Ayrshire",
    "Brown Swiss", "Highland", "Dexter", "Shorthorn", "Belgian Blue",
    # Indian breeds
    "Gir", "Sahiwal", "Red Sindhi", "Tharparkar", "Kankrej",
    "Rathi", "Hariana", "Ongole", "Murrah", "Khillari",
    "Nagori", "Bachaur", "Ponwar", "Dangi"
]

# Define Models
class Prediction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    breed_name: str
    image_filename: str
    image_hash: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PredictionResponse(BaseModel):
    id: str
    breed_name: str
    image_filename: str
    timestamp: str

# Helper function to calculate image hash
def calculate_image_hash(file_path: Path) -> str:
    """Calculate MD5 hash of image file"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

# AI Vision prediction function
async def predict_breed_with_vision(image_path: Path) -> tuple[str, bool]:
    """
    Use OpenAI Vision API to detect if image contains cattle and identify breed
    Returns: (breed_name, is_cattle)
    """
    try:
        # Get API key
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise ValueError("EMERGENT_LLM_KEY not found in environment")
        
        # Read image and convert to base64
        with open(image_path, "rb") as image_file:
            image_data = image_file.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Create LLM chat instance
        chat = LlmChat(
            api_key=api_key,
            session_id=f"breed_detection_{uuid.uuid4()}",
            system_message="You are an expert cattle breed identification system. Analyze images to detect if they contain cattle and identify the specific breed."
        ).with_model("openai", "gpt-4o")
        
        # Create image content
        image_content = ImageContent(image_base64=image_base64)
        
        # Create user message with image
        user_message = UserMessage(
            text=f"""Analyze this image carefully and respond in this EXACT format:

1. First, determine if this image contains cattle/cows/bovines.
2. If YES, identify the specific cattle breed from this list: {', '.join(CATTLE_BREEDS)}
3. If NO cattle detected, respond with: "NOT_CATTLE"

Response format:
- If cattle detected: Just write the breed name exactly as it appears in the list (e.g., "Holstein" or "Gir")
- If not cattle: Write exactly "NOT_CATTLE"

Do not include any explanation, just the breed name or NOT_CATTLE.""",
            file_contents=[image_content]
        )
        
        # Get response from AI
        response = await chat.send_message(user_message)
        response_text = response.strip()
        
        # Check if cattle detected
        if "NOT_CATTLE" in response_text.upper():
            return "", False
        
        # Extract breed name - match against our list
        for breed in CATTLE_BREEDS:
            if breed.lower() in response_text.lower():
                return breed, True
        
        # If AI returned something but not in our list, return the response as-is
        # This handles cases where AI might identify a breed not in our list
        return response_text, True
        
    except Exception as e:
        logger.error(f"Vision API error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Breed_sense API - Cattle Breed Identification"}

@api_router.post("/predict", response_model=PredictionResponse)
async def predict_breed(file: UploadFile = File(...)):
    """Accept image upload and return breed prediction"""
    try:
        # Validate file is an image
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Save uploaded file temporarily
        file_id = str(uuid.uuid4())
        file_extension = file.filename.split(".")[-1] if "." in file.filename else "jpg"
        filename = f"{file_id}.{file_extension}"
        file_path = UPLOADS_DIR / filename
        
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Calculate image hash for consistency
        image_hash = calculate_image_hash(file_path)
        
        # Check if we've seen this image before
        existing_prediction = await db.predictions.find_one({"image_hash": image_hash})
        
        if existing_prediction:
            # Return existing prediction for same image
            return PredictionResponse(
                id=existing_prediction['id'],
                breed_name=existing_prediction['breed_name'],
                image_filename=existing_prediction['image_filename'],
                timestamp=existing_prediction['timestamp']
            )
        
        # Use AI Vision to detect cattle and identify breed
        breed_name, is_cattle = await predict_breed_with_vision(file_path)
        
        if not is_cattle:
            # Delete the uploaded file if not cattle
            file_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400, 
                detail="This image does not appear to contain cattle. Please upload a valid cattle image."
            )
        
        # Create prediction object
        prediction = Prediction(
            breed_name=breed_name,
            image_filename=filename,
            image_hash=image_hash
        )
        
        # Save to MongoDB
        doc = prediction.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.predictions.insert_one(doc)
        
        # Return response
        return PredictionResponse(
            id=prediction.id,
            breed_name=prediction.breed_name,
            image_filename=prediction.image_filename,
            timestamp=doc['timestamp']
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error processing image")

@api_router.get("/predictions/recent", response_model=List[PredictionResponse])
async def get_recent_predictions():
    """Get recent predictions (last 20)"""
    try:
        predictions = await db.predictions.find(
            {},
            {"_id": 0}
        ).sort("timestamp", -1).limit(20).to_list(20)
        
        return [
            PredictionResponse(
                id=pred['id'],
                breed_name=pred['breed_name'],
                image_filename=pred['image_filename'],
                timestamp=pred['timestamp']
            )
            for pred in predictions
        ]
    except Exception as e:
        logger.error(f"Error fetching predictions: {str(e)}")
        raise HTTPException(status_code=500, detail="Error fetching predictions")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()