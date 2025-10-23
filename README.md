# AI Services

A full-stack web application providing AI-powered services:

1. **Face Detection and Recognition**: Upload and compare images to detect and recognize faces.
2. **Text-to-Speech (TTS)**: Convert text to natural-sounding speech using the Kokoro TTS model.
3. **Emotional Journal**: Capture emotions through facial recognition and create personalized journal entries with AI-generated prompts and voice reading.

## Features

### Face Detection and Recognition
- Upload two images to detect if they contain the same person
- Advanced face detection using OpenCV and YuNet model
- Face feature matching with confidence scores
- Visual feedback with match results

### Text-to-Speech
- Convert any text to natural-sounding speech
- Multiple voice options (American, British)
- Real-time audio playback in the browser
- High-quality audio generation using Kokoro TTS model

### Emotional Journal
- Real-time camera capture for emotion detection
- AI-powered facial emotion analysis using FER (Facial Expression Recognition)
- Personalized journal prompts based on detected emotions
- Voice reading of journal entries using TTS
- Secure user authentication and journal history storage
- Emotion-based color coding and visual feedback

## Technology Stack

### Backend
- **Python** with **Flask** for the REST API
- **OpenCV** for face detection and recognition
- **FER (Facial Expression Recognition)** for emotion detection
- **Kokoro TTS** for text-to-speech generation
- **NumPy** and **SoundFile** for audio processing
- **SQLite** database for user data and journal entries

### Frontend
- **React** for the UI components and state management
- **Material-UI** for modern, responsive design
- **Framer Motion** for smooth animations
- **React Router** for navigation

## Installation

```bash
# Clone the repository
git clone https://github.com/amirqeysarbeigi/ai_services.git
cd ai_services

# Install Python dependencies
pip install -r requirements.txt

# Install JS dependencies
npm install

# Install ffmpeg for MP3 conversion (optional, for download functionality)
# Windows: Download from https://ffmpeg.org/download.html
# macOS: brew install ffmpeg
# Ubuntu/Debian: sudo apt install ffmpeg
```

## Usage

1. Start the backend server:
```bash
python app.py
```

2. Start the frontend development server:
```bash
npm start
```

3. Access the application at http://localhost:3000

## API Endpoints

### Face Detection
- **POST** `/api/face-detection`
  - Upload two images for comparison
  - Returns match result and confidence scores

### Text-to-Speech
- **POST** `/api/tts`
  - Convert text to speech
  - Parameters: `text` (required), `voice` (optional)
  - Returns base64-encoded audio

### Emotional Journal
- **POST** `/api/emotion-detection`
  - Detect emotions from facial images
  - Returns emotion type and confidence scores
- **POST** `/api/journal/entry`
  - Create a new journal entry
  - Parameters: `emotion`, `emotion_confidence`, `entry_text`
- **GET** `/api/journal/entries`
  - Retrieve user's journal entries with pagination

### Health Check
- **GET** `/api/health`
  - Check if all services are operational

## Project Structure

```
ai_services/
├── app.py                 # Flask backend server
├── tts_manager.py         # TTS service implementation
├── requirements.txt       # Python dependencies
├── public/                # Static files
├── src/                   # React application
│   ├── components/        # UI components
│   │   ├── FaceDetection.js
│   │   ├── TextToSpeech.js
│   │   ├── EmotionalJournal.js
│   │   ├── Home.js
│   │   ├── Navbar.js
│   │   └── AuthPage.js
│   ├── context/           # React context providers
│   │   ├── AuthContext.js
│   │   └── ThemeContext.js
│   ├── App.js             # Main React component
│   └── index.js           # Entry point
├── models/                # ML models for face detection
└── instance/              # SQLite database files
```

## Development

This project was developed as a final university project, demonstrating the integration of AI services into a web application. It uses pre-trained models for both face recognition and text-to-speech synthesis.

### Future Improvements
- Support for more TTS voices
- Batch processing for multiple images
- Improved error handling and feedback
- Emotion trend analysis over time
- Export journal entries to PDF
- Social sharing of journal insights

## Credits

- Face detection models: YuNet and SFace
- Text-to-speech model: Kokoro-82M
- Emotion detection: FER (Facial Expression Recognition) library