# 🤖 AI Services Platform

A comprehensive full-stack web application that integrates multiple AI-powered services into a unified platform. Built with modern web technologies and cutting-edge AI models, this platform provides face detection, text-to-speech synthesis, and emotional journaling capabilities.

## 🌟 Features

### 🔍 Face Detection & Recognition
- **Advanced Face Matching**: Upload two images to detect if they contain the same person
- **High Accuracy**: Powered by OpenCV's YuNet and SFace models
- **Real-time Processing**: Instant results with confidence scores
- **Visual Feedback**: Clear match/no-match indicators with detailed analysis
- **Request Tracking**: Daily usage statistics and request monitoring

### 🎤 Text-to-Speech (TTS)
- **Natural Voice Synthesis**: Convert text to lifelike speech using Kokoro TTS model
- **Multiple Voice Options**: 
  - American English (Default)
  - British English
- **High-Quality Audio**: 24kHz sample rate for crisp, clear audio
- **MP3 Download**: Download generated audio files for offline use
- **Real-time Playback**: Instant audio playback in the browser
- **Smart Fallback**: Automatic WAV conversion if MP3 generation fails

### 📖 Emotional Journal
- **AI-Powered Emotion Detection**: Real-time facial emotion analysis using FER
- **Personalized Prompts**: AI-generated journal prompts based on detected emotions
- **Voice Reading**: Listen to your journal entries with TTS
- **Secure Storage**: User authentication with encrypted journal entries
- **Emotion Tracking**: Visual emotion indicators with color-coded feedback
- **History Management**: View and manage your emotional journal history
- **Camera Integration**: Real-time camera capture for emotion detection

### 📧 Contact System
- **Email Integration**: Send messages directly to the administrator
- **Form Validation**: Comprehensive input validation and error handling
- **Gmail Integration**: Secure email delivery using Gmail SMTP
- **Real-time Feedback**: Instant success/error notifications

## 🛠️ Technology Stack

### Backend
- **Python 3.11+** - Core programming language
- **Flask** - Web framework and REST API
- **Flask-CORS** - Cross-origin resource sharing
- **Flask-Mail** - Email functionality
- **Flask-SQLAlchemy** - Database ORM
- **Flask-Login** - User authentication
- **OpenCV** - Computer vision and face detection
- **FER** - Facial Expression Recognition
- **Kokoro TTS** - Text-to-speech synthesis
- **NumPy** - Numerical computing
- **SoundFile** - Audio processing
- **SQLite** - Database storage

### Frontend
- **React 18** - UI framework
- **Material-UI (MUI)** - Component library
- **Framer Motion** - Animation library
- **React Router** - Client-side routing
- **Axios** - HTTP client (implicit)

### AI Models
- **YuNet** - Face detection model
- **SFace** - Face recognition model
- **Kokoro-82M** - Text-to-speech model
- **FER** - Emotion detection model

## 📦 Installation

### Prerequisites
- Python 3.11 or higher
- Node.js 16 or higher
- npm or yarn
- FFmpeg (optional, for MP3 conversion)

### Step 1: Clone the Repository
```bash
git clone https://github.com/amirqeysarbeigi/ai_services.git
cd ai_services
```

### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Install JavaScript Dependencies
```bash
npm install
```

### Step 4: Install FFmpeg (Optional)
For MP3 download functionality:

**Windows:**
```bash
# Download from https://ffmpeg.org/download.html
# Or use chocolatey:
choco install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

### Step 5: Email Configuration
1. Create a `mail_pass.txt` file in the project root
2. Add your Gmail App Password (16 characters without spaces)
3. Ensure 2-Factor Authentication is enabled on your Gmail account

## 🚀 Usage

### Development Mode

1. **Start the Backend Server:**
```bash
python app.py
```
The Flask server will start on `http://localhost:5000`

2. **Start the Frontend Development Server:**
```bash
npm start
```
The React app will start on `http://localhost:3000`

3. **Access the Application:**
Open your browser and navigate to `http://localhost:3000`

### Production Deployment

1. **Build the Frontend:**
```bash
npm run build
```

2. **Configure Environment Variables:**
```bash
export FLASK_ENV=production
export SECRET_KEY=your-secret-key
```

3. **Start the Production Server:**
```bash
python app.py
```

## 📡 API Endpoints

### Authentication
- **POST** `/api/signup` - User registration
- **POST** `/api/login` - User login
- **POST** `/api/logout` - User logout

### Face Detection
- **POST** `/api/face-detection` - Compare two images for face matching
  - **Parameters:** `image1`, `image2` (base64 encoded images)
  - **Response:** Match result, confidence scores, face locations

### Text-to-Speech
- **POST** `/api/tts` - Convert text to speech
- **POST** `/api/voice-clone` - Alias for TTS endpoint
  - **Parameters:** `text` (required), `voice` (optional: `af_heart`, `en_GB`)
  - **Response:** Base64 encoded audio, download information

### Emotional Journal
- **POST** `/api/emotion-detection` - Detect emotions from facial images
  - **Parameters:** `image` (base64 encoded)
  - **Response:** Emotion type, confidence scores
- **POST** `/api/journal/entry` - Create journal entry
  - **Parameters:** `emotion`, `emotion_confidence`, `entry_text`
- **GET** `/api/journal/entries` - Retrieve journal entries
  - **Parameters:** `page`, `per_page` (pagination)
- **GET** `/api/journal/entry/<id>` - Get specific journal entry

### Contact & Reports
- **POST** `/api/contact` - Send contact form message
- **GET** `/api/reports/today` - Get today's request statistics
- **GET** `/api/health` - Health check for all services

## 📁 Project Structure

```
ai_services/
├── 📄 app.py                    # Flask backend server
├── 📄 tts_manager.py            # TTS service implementation
├── 📄 requirements.txt          # Python dependencies
├── 📄 package.json              # Node.js dependencies
├── 📄 mail_pass.txt             # Email credentials (create this)
├── 📁 public/                   # Static files
│   └── index.html
├── 📁 src/                      # React application
│   ├── 📄 App.js               # Main React component
│   ├── 📄 index.js             # Entry point
│   ├── 📁 components/          # UI components
│   │   ├── 📄 Home.js          # Landing page
│   │   ├── 📄 FaceDetection.js  # Face detection interface
│   │   ├── 📄 TextToSpeech.js  # TTS interface
│   │   ├── 📄 VoiceClone.js    # Alternative TTS interface
│   │   ├── 📄 EmotionalJournal.js # Emotional journal
│   │   ├── 📄 AuthPage.js       # Authentication
│   │   ├── 📄 HistoryPage.js   # Journal history
│   │   ├── 📄 ContactUs.js     # Contact form
│   │   ├── 📄 AboutUs.js       # About page
│   │   ├── 📄 Navbar.js        # Navigation
│   │   ├── 📄 Footer.js        # Footer
│   │   ├── 📄 ProtectedRoute.js # Route protection
│   │   └── 📁 ui/              # UI components
│   │       ├── 📄 CircularProgressWithLabel.js
│   │       └── 📄 WaveformSVG.js
│   └── 📁 context/             # React context providers
│       ├── 📄 AuthContext.js   # Authentication context
│       └── 📄 ThemeContext.js  # Theme context
├── 📁 models/                  # ML models
│   ├── 📄 face_detection_yunet_2023mar.onnx
│   └── 📄 face_recognition_sface_2021dec.onnx
├── 📁 instance/               # Database files
│   └── 📄 site.db
└── 📁 Samples/                # Sample files
    ├── 📁 Sample Pictures/     # Sample images
    ├── 📁 Sample Videos/       # Sample videos
    └── 📁 Sample Voices/       # Sample audio files
```

## 🔧 Configuration

### Environment Variables
- `SECRET_KEY` - Flask secret key for sessions
- `MAIL_USERNAME` - Gmail username (optional, defaults to hardcoded value)
- `MAIL_PASSWORD` - Gmail app password (optional, reads from mail_pass.txt)

### Database Configuration
- **SQLite** database stored in `instance/site.db`
- **Automatic table creation** on first run
- **User authentication** with password hashing
- **Journal entries** with emotion tracking

### Email Configuration
- **Gmail SMTP** server configuration
- **App Password** authentication
- **Contact form** integration
- **Error handling** and fallback mechanisms

## 🎯 Key Features Explained

### Face Detection Algorithm
1. **Image Preprocessing**: Resize and normalize input images
2. **Face Detection**: Use YuNet model to detect faces
3. **Feature Extraction**: Extract facial features using SFace
4. **Similarity Matching**: Compare feature vectors using cosine similarity
5. **Confidence Scoring**: Calculate match confidence based on threshold

### TTS Pipeline
1. **Text Validation**: Check input text length and content
2. **Voice Selection**: Map frontend voice codes to Kokoro voice codes
3. **Language Pipeline**: Select appropriate language pipeline (American/British)
4. **Audio Generation**: Generate WAV audio using Kokoro model
5. **MP3 Conversion**: Convert to MP3 using FFmpeg (with WAV fallback)
6. **Base64 Encoding**: Encode audio for web transmission

### Emotion Detection Process
1. **Image Capture**: Real-time camera capture or file upload
2. **Face Detection**: Locate faces in the image
3. **Emotion Analysis**: Use FER model to detect emotions
4. **Confidence Scoring**: Calculate emotion confidence scores
5. **Prompt Generation**: Generate personalized journal prompts
6. **Voice Synthesis**: Convert journal entries to speech

## 🚨 Troubleshooting

### Common Issues

**1. TTS Not Working**
- Check if Kokoro model is downloaded
- Verify FFmpeg installation for MP3 conversion
- Check console logs for error messages

**2. Face Detection Errors**
- Ensure images contain clear, visible faces
- Check image format (JPEG, PNG supported)
- Verify OpenCV installation

**3. Email Not Sending**
- Verify Gmail App Password in `mail_pass.txt`
- Check 2-Factor Authentication is enabled
- Ensure `mail_pass.txt` has correct format (no spaces)

**4. Database Issues**
- Delete `instance/site.db` to reset database
- Check file permissions
- Verify SQLite installation

### Debug Mode
Enable debug mode by setting `debug=True` in `app.py`:
```python
if __name__ == '__main__':
    app.run(debug=True)
```

## 🔒 Security Features

- **Password Hashing**: Secure password storage using Werkzeug
- **Session Management**: Flask-Login for secure sessions
- **CORS Protection**: Configured CORS for API endpoints
- **Input Validation**: Comprehensive input validation and sanitization
- **SQL Injection Prevention**: SQLAlchemy ORM protection
- **File Upload Security**: Image validation and processing

## 📊 Performance Optimizations

- **Model Caching**: Pre-loaded AI models for faster inference
- **Image Compression**: Automatic image resizing for processing
- **Audio Optimization**: Efficient audio encoding and compression
- **Database Indexing**: Optimized database queries
- **Frontend Optimization**: React component optimization and lazy loading

## 🎨 UI/UX Features

- **Responsive Design**: Mobile-first responsive layout
- **Dark/Light Theme**: Automatic theme switching
- **Smooth Animations**: Framer Motion animations
- **Loading States**: Comprehensive loading indicators
- **Error Handling**: User-friendly error messages
- **Accessibility**: ARIA labels and keyboard navigation

## 🔮 Future Enhancements

- **Multi-language Support**: Support for more languages in TTS
- **Advanced Emotion Analysis**: Emotion trend analysis over time
- **Batch Processing**: Process multiple images simultaneously
- **Export Features**: PDF export for journal entries
- **Social Features**: Share journal insights
- **Mobile App**: React Native mobile application
- **API Rate Limiting**: Implement rate limiting for production
- **Cloud Deployment**: Docker containerization and cloud deployment

## 👥 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Amir Gheysarbeygi**
- Email: amir.gheysarbeygi@gmail.com
- Telegram: amirqeysarbeigi
- Phone: +98 935 215 2461

## 🙏 Acknowledgments

- **OpenCV** team for computer vision tools
- **Hugging Face** for AI model hosting
- **Kokoro** team for TTS model
- **FER** library for emotion detection
- **Material-UI** team for UI components
- **React** team for the frontend framework
- **Flask** team for the backend framework

---

**Built with ❤️ for AI-powered web applications**