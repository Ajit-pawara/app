https://cowvision-1.preview.emergentagent.com/

https://breed-details-view.preview.emergentagent.com/


https://breed-vision-2.preview.emergentagent.com/


https://ajit-pawara.github.io/app/
# BreedSense - AI-Powered Cattle Breed Identification

A modern, fully responsive web application for identifying cattle breeds from images using AI technology.

## Features

- **Image Upload**: Drag & drop or click to upload cattle images
- **Breed Identification**: Mock AI predictions with 20-30 cattle breeds (ready for ML model integration)
- **Recent Predictions**: View history of recent identifications
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices
- **Modern UI**: Glass-morphism design with smooth animations
- **Real-time Updates**: Instant prediction results with confidence scores

## Tech Stack

### Frontend
- **React 19**: Modern React with hooks
- **TailwindCSS**: Utility-first CSS framework
- **Shadcn/UI**: High-quality UI components
- **Axios**: HTTP client for API calls
- **Sonner**: Toast notifications
- **Lucide React**: Modern icon library

### Backend
- **FastAPI**: High-performance Python web framework
- **MongoDB**: NoSQL database for storing predictions
- **Motor**: Async MongoDB driver
- **Python 3.10+**: Modern Python with async/await

## Project Structure

```
Breed_sense/
├── backend/
│   ├── server.py              # FastAPI application
│   ├── requirements.txt       # Python dependencies
│   ├── .env                  # Environment variables
│   └── uploads/              # Uploaded images directory
├── frontend/
│   ├── public/               # Static assets
│   ├── src/
│   │   ├── App.js           # Main React component
│   │   ├── App.css          # Application styles
│   │   ├── index.js         # React entry point
│   │   ├── index.css        # Global styles
│   │   └── components/      # React components
│   ├── package.json         # Node dependencies
│   └── .env                 # Frontend environment variables
└── README.md                # This file
```

## Installation & Setup

### Prerequisites
- Node.js 16+ and yarn
- Python 3.10+
- MongoDB (local or cloud instance)

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`:
```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=breed_sense
CORS_ORIGINS=*
```

4. Start the backend server:
```bash
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

The API will be available at `http://localhost:8001`

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
yarn install
```

3. Configure environment variables in `.env`:
```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

4. Start the development server:
```bash
yarn start
```

The app will open at `http://localhost:3000`

## API Endpoints

### GET /api/
Health check endpoint
```json
{
  "message": "Breed_sense API - Cattle Breed Identification"
}
```

### POST /api/predict
Upload image and get breed prediction

**Request:**
- Method: POST
- Content-Type: multipart/form-data
- Body: `file` (image file)

**Response:**
```json
{
  "id": "uuid",
  "breed_name": "Holstein",
  "confidence": 0.89,
  "image_filename": "uuid.jpg",
  "timestamp": "2025-01-13T03:28:00.000Z"
}
```

### GET /api/predictions/recent
Get recent predictions (last 20)

**Response:**
```json
[
  {
    "id": "uuid",
    "breed_name": "Gir",
    "confidence": 0.92,
    "image_filename": "uuid.jpg",
    "timestamp": "2025-01-13T03:28:00.000Z"
  }
]
```

## Supported Cattle Breeds

### International Breeds
- Holstein, Jersey, Angus, Hereford, Simmental, Charolais, Limousin, Brahman, Guernsey, Ayrshire, Brown Swiss, Highland, Dexter, Shorthorn, Belgian Blue

### Indian Breeds
- Gir, Sahiwal, Red Sindhi, Tharparkar, Kankrej, Rathi, Hariana, Ongole, Murrah, Khillari, Nagori, Bachaur, Ponwar, Dangi

## Deployment

### Frontend Deployment (GitHub Pages)

1. Install gh-pages:
```bash
yarn add -D gh-pages
```

2. Add to `package.json`:
```json
{
  "homepage": "https://yourusername.github.io/breed-sense",
  "scripts": {
    "predeploy": "yarn build",
    "deploy": "gh-pages -d build"
  }
}
```

3. Deploy:
```bash
yarn deploy
```

### Backend Deployment

#### Option 1: Render.com
1. Create account on [Render](https://render.com)
2. Create new Web Service
3. Connect your GitHub repository
4. Configure:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn server:app --host 0.0.0.0 --port $PORT`
5. Add environment variables (MONGO_URL, DB_NAME, CORS_ORIGINS)
6. Deploy

#### Option 2: Railway.app
1. Create account on [Railway](https://railway.app)
2. Create new project
3. Deploy from GitHub
4. Add environment variables
5. Railway auto-detects Python and deploys

### MongoDB Setup

#### MongoDB Atlas (Cloud)
1. Create account on [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create a cluster
3. Get connection string
4. Update MONGO_URL in backend/.env

## Future Enhancements

### ML Model Integration
The backend is structured to easily integrate a machine learning model:

1. Replace the `mock_predict_breed()` function in `server.py`
2. Load your trained model (TensorFlow, PyTorch, etc.)
3. Process the uploaded image
4. Return actual predictions

Example:
```python
import tensorflow as tf

model = tf.keras.models.load_model('path/to/model')

def predict_breed(image_path: str) -> tuple[str, float]:
    img = preprocess_image(image_path)
    predictions = model.predict(img)
    breed_idx = np.argmax(predictions)
    confidence = float(predictions[0][breed_idx])
    return CATTLE_BREEDS[breed_idx], confidence
```

## License

MIT License - feel free to use for learning or commercial purposes.

---

Built with React, FastAPI, and MongoDB
