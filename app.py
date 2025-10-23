from flask import Flask, request, jsonify
from flask_cors import cross_origin, CORS
from flask import render_template_string
from flask_mail import Mail, Message
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import numpy as np
from PIL import Image
import io
import os
import tempfile
import base64
import cv2
from pathlib import Path
from tts_manager import TTSManager
from fer import FER 
from datetime import datetime, timedelta

app = Flask(__name__)

# Flask-SQLAlchemy configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db' # Using SQLite database
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Cookie/session settings for cross-origin dev (localhost/127.0.0.1)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['REMEMBER_COOKIE_SAMESITE'] = 'Lax'
app.config['REMEMBER_COOKIE_SECURE'] = False
app.config['REMEMBER_COOKIE_HTTPONLY'] = True
db = SQLAlchemy(app)

# Flask-Login configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'a_very_secret_key_for_dev') # Change in production!
app.config['PERMANENT_SESSION_LIFETIME'] = 24 * 60 * 60  # 24 hours in seconds
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Optional: Set the login route

# CORS configuration for API routes
CORS(app, resources={r"/api/*": {
    "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
    "supports_credentials": True
}})

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Return JSON instead of redirect when unauthorized (prevents CORS/network errors)
@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({'error': 'Unauthorized'}), 401

# Database Models

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())
    requests = db.relationship('ServiceRequest', backref='author', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"

class ServiceRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    service_type = db.Column(db.String(50), nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.now())
    result_data = db.Column(db.Text)

    def __repr__(self):
        return f"ServiceRequest('{self.service_type}', '{self.timestamp}')"

class JournalEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    emotion = db.Column(db.String(20), nullable=False)  # happy, sad, angry, surprised, etc.
    emotion_confidence = db.Column(db.Float, nullable=False)
    entry_text = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.now())
    
    def __repr__(self):
        return f"JournalEntry('{self.emotion}', '{self.timestamp}')"

# Create database tables if they don't exist
with app.app_context():
    db.create_all()

# Configure Flask-Mail
def load_email_credentials():
    """Load email credentials from mail_pass.txt file"""
    try:
        with open('mail_pass.txt', 'r') as f:
            password = f.read().strip().replace(' ', '')  # Remove spaces from app password
        return password
    except FileNotFoundError:
        print("WARNING: mail_pass.txt not found. Email functionality will not work.")
        return None

# Load email password
email_password = load_email_credentials()
print(f"Email password loaded: {'Yes' if email_password else 'No'}")
if email_password:
    print(f"Password length: {len(email_password)}")
    print(f"Password starts with: {email_password[:4]}...")

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'amir.gheysarbeygi@gmail.com'  # Your email
app.config['MAIL_PASSWORD'] = email_password  # App password from file
app.config['MAIL_DEFAULT_SENDER'] = 'amir.gheysarbeygi@gmail.com'

mail = Mail(app)

# Initialize TTS manager
print("Initializing TTS manager...")
tts_manager = TTSManager()
if not tts_manager.is_available():
    print("WARNING: TTS model failed to initialize. Voice cloning will not be available.")
else:
    print("TTS model initialized successfully")

# Initialize emotion detector (simplified version)
print("Initializing emotion detector...")
emotion_detector = None  # We'll use a simplified approach
print("Using simplified emotion detection")

# Load face detection and recognition models
FACE_DETECTION_MODEL = os.path.join('models', 'face_detection_yunet_2023mar.onnx')
FACE_RECOGNITION_MODEL = os.path.join('models', 'face_recognition_sface_2021dec.onnx')

try:
    face_detector = cv2.FaceDetectorYN.create(
        FACE_DETECTION_MODEL, "", (320, 320), 0.6, 0.3, 5000
    )
    face_recognizer = cv2.FaceRecognizerSF.create(FACE_RECOGNITION_MODEL, "")
    print("Successfully loaded face detection and recognition models")
except Exception as e:
    print(f"Error loading models: {str(e)}")
    face_detector = None
    face_recognizer = None

# Fallback Haar cascade for face detection
try:
    haar_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    if haar_cascade.empty():
        print("WARNING: Haar cascade failed to load")
        haar_cascade = None
    else:
        print("Haar cascade loaded for fallback face detection")
except Exception as e:
    print(f"WARNING: Could not initialize Haar cascade: {str(e)}")
    haar_cascade = None

def preprocess_image(img):
    # Resize large images while maintaining aspect ratio
    max_dimension = 1500
    height, width = img.shape[:2]
    
    if height > max_dimension or width > max_dimension:
        scale = max_dimension / max(height, width)
        new_width = int(width * scale)
        new_height = int(height * scale)
        img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
    
    return img

def detect_faces(image):
    """Try YuNet first; if no faces, fallback to Haar cascade."""
    faces = (None, None)
    if face_detector is not None:
        try:
            face_detector.setInputSize((image.shape[1], image.shape[0]))
            faces = face_detector.detect(image)
            if faces is not None and faces[1] is not None and len(faces[1]) > 0:
                return faces
        except Exception as e:
            print(f"YuNet detection error: {str(e)}")

    # Fallback to Haar cascade
    try:
        if haar_cascade is not None:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            rects = haar_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
            if rects is not None and len(rects) > 0:
                # Emulate YuNet output format minimally: [x, y, w, h, score, kps...]
                dets = []
                for (x, y, w, h) in rects:
                    dets.append([float(x), float(y), float(w), float(h), 1.0])
                return (None, np.array(dets, dtype=np.float32))
    except Exception as e:
        print(f"Haar fallback error: {str(e)}")

    return (None, None)

def extract_features(image, faces):
    if face_recognizer is None:
        raise Exception("Face recognizer model not loaded")
    
    if faces[1] is None or len(faces[1]) == 0:
        return None
    
    face_align = face_recognizer.alignCrop(image, faces[1][0])
    face_features = face_recognizer.feature(face_align)
    return face_features

def compare_faces(features1, features2):
    if face_recognizer is None:
        raise Exception("Face recognizer model not loaded")
    
    l2_score = face_recognizer.match(
        face_feature1=features1,
        face_feature2=features2,
        dis_type=cv2.FACE_RECOGNIZER_SF_FR_NORM_L2,
    )
    
    cosine_score = face_recognizer.match(
        face_feature1=features1,
        face_feature2=features2,
        dis_type=cv2.FACE_RECOGNIZER_SF_FR_COSINE,
    )
    
    return {
        'l2_score': float(l2_score),
        'cosine_score': float(cosine_score)
    }

def detect_emotion(image):
    """Use FER model for emotion detection"""
    try:
        # 1) Detect faces and crop the most confident/largest face for better accuracy
        faces = detect_faces(image)

        def crop_face(img, faces_tuple):
            if not faces_tuple or faces_tuple[1] is None or len(faces_tuple[1]) == 0:
                return None
            detections = faces_tuple[1]
            # Choose face: prefer highest score if available, else largest area
            best_idx = 0
            best_key = -1.0
            for idx, det in enumerate(detections):
                x, y, w, h = det[:4]
                score = det[4] if len(det) > 4 else 1.0
                key = float(score) * float(w * h)
                if key > best_key:
                    best_key = key
                    best_idx = idx
            x, y, w, h = detections[best_idx][:4]
            # Pad bbox slightly
            pad = 0.2
            x0 = max(int(x - w * pad), 0)
            y0 = max(int(y - h * pad), 0)
            x1 = min(int(x + w * (1 + pad)), img.shape[1])
            y1 = min(int(y + h * (1 + pad)), img.shape[0])
            if x1 <= x0 or y1 <= y0:
                return None
            return img[y0:y1, x0:x1]

        face_roi_bgr = crop_face(image, faces)
        target_bgr = face_roi_bgr if face_roi_bgr is not None else image

        # Convert BGR -> RGB for FER
        image_rgb = cv2.cvtColor(target_bgr, cv2.COLOR_BGR2RGB)

        # 2) Initialize FER without its own face detector; we already cropped
        detector = FER(mtcnn=False)

        # Prefer top_emotion for simplicity
        emotion, score = detector.top_emotion(image_rgb)

        all_emotions = None
        # Try to get full emotion distribution using detect_emotions (available in FER)
        try:
            detections = detector.detect_emotions(image_rgb)
            if detections and isinstance(detections, list):
                emotions_map = detections[0].get('emotions') if isinstance(detections[0], dict) else None
                if isinstance(emotions_map, dict) and emotions_map:
                    all_emotions = emotions_map
                    if not emotion:
                        emotion = max(emotions_map, key=emotions_map.get)
                        score = emotions_map[emotion]
        except Exception:
            pass

        if emotion and score is not None:
            print(f"Detected emotion: {emotion} with confidence score: {score:.2f}")
            result = {
                'emotion': emotion,
                'confidence': float(score)
            }
            if isinstance(all_emotions, dict):
                result['all_emotions'] = all_emotions
            return result
        return None
    
    except Exception as e:
        print(f"Error in emotion detection: {str(e)}")
        return None

@app.route('/api/emotion-detection', methods=['POST'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def emotion_detection():
    try:
        print("Received emotion detection request")
        if 'image' not in request.files:
            return jsonify({'error': 'Image is required'}), 400

        image = request.files['image']
        print(f"Received image: {image.filename}")
        print(f"Image content type: {image.content_type}")
        print(f"Image content length: {image.content_length}")
        
        # Reset file pointer to beginning
        image.seek(0)
        
        # Read image data
        image_data = image.read()
        print(f"Image data length: {len(image_data) if image_data else 'None'}")
        
        if not image_data:
            return jsonify({'error': 'No image data received. Please ensure the image was captured properly.'}), 400
            
        # Convert to numpy array and decode
        nparr = np.frombuffer(image_data, np.uint8)
        print(f"Numpy array shape: {nparr.shape}")
        
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return jsonify({'error': 'Failed to decode image. Please ensure the image is in a supported format (JPEG, PNG, etc.)'}), 400
            
        print(f"Image shape: {img.shape}")
        
        # Preprocess image
        img = preprocess_image(img)
        
        # Detect emotion
        emotion_result = detect_emotion(img)
        
        if emotion_result is None:
            return jsonify({'error': 'No face found or emotion could not be detected'}), 400
        
        print(f"Emotion detection result: {emotion_result}")

        # Log the request if user is logged in
        if current_user.is_authenticated:
            try:
                request_log = ServiceRequest(
                    user_id=current_user.id,
                    service_type='emotion-detection',
                    result_data=jsonify(emotion_result).get_data(as_text=True)
                )
                db.session.add(request_log)
                db.session.commit()
                print("Emotion detection request logged for user: ", current_user.username)
            except Exception as log_error:
                print(f"Error logging emotion detection request: {str(log_error)}")
                db.session.rollback()

        return jsonify(emotion_result)
        
    except Exception as e:
        print(f"Error in emotion detection: {str(e)}")
        # Log the error request if user is logged in
        if current_user.is_authenticated:
             try:
                 request_log = ServiceRequest(
                     user_id=current_user.id,
                     service_type='emotion-detection',
                     result_data=f'Error: {str(e)}'
                 )
                 db.session.add(request_log)
                 db.session.commit()
                 print("Emotion detection error logged for user: ", current_user.username)
             except Exception as log_error:
                 print(f"Error logging emotion detection error: {str(log_error)}")
                 db.session.rollback()

        return jsonify({'error': str(e)}), 500

@app.route('/api/journal/entry', methods=['POST'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def create_journal_entry():
    try:
        data = request.json
        emotion = data.get('emotion')
        emotion_confidence = data.get('emotion_confidence')
        entry_text = data.get('entry_text')

        if not all([emotion, emotion_confidence is not None, entry_text]):
            return jsonify({'error': 'All fields are required'}), 400

        # Create journal entry
        journal_entry = JournalEntry(
            user_id=current_user.id,
            emotion=emotion,
            emotion_confidence=emotion_confidence,
            entry_text=entry_text
        )

        db.session.add(journal_entry)
        db.session.commit()

        return jsonify({
            'message': 'Journal entry created successfully!',
            'entry_id': journal_entry.id
        }), 201

    except Exception as e:
        print(f"Error creating journal entry: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Failed to create journal entry', 'details': str(e)}), 500

@app.route('/api/journal/entries', methods=['GET'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["GET", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def get_journal_entries():
    try:
        # Get query parameters for pagination
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Query journal entries for the current user
        entries = JournalEntry.query.filter_by(user_id=current_user.id)\
            .order_by(JournalEntry.timestamp.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)

        # Prepare the data for JSON response
        entries_data = []
        for entry in entries.items:
            entries_data.append({
                'id': entry.id,
                'emotion': entry.emotion,
                'emotion_confidence': entry.emotion_confidence,
                'entry_text': entry.entry_text,
                'timestamp': entry.timestamp.isoformat()
            })

        return jsonify({
            'entries': entries_data,
            'total': entries.total,
            'pages': entries.pages,
            'current_page': page
        }), 200

    except Exception as e:
        print(f"Error fetching journal entries: {str(e)}")
        return jsonify({'error': 'Failed to fetch journal entries', 'details': str(e)}), 500

@app.route('/api/face-detection', methods=['POST'])
@login_required
@cross_origin(origins=["http://localhost:3000", "http://127.0.0.1:3000"], methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def face_detection():
    try:
        print("Received face detection request")
        if 'image1' not in request.files or 'image2' not in request.files:
            return jsonify({'error': 'Both images are required'}), 400

        image1 = request.files['image1']
        image2 = request.files['image2']
        
        print(f"Received images: image1={image1.filename}, image2={image2.filename}")
        
        # Read images
        img1 = cv2.imdecode(np.frombuffer(image1.read(), np.uint8), cv2.IMREAD_COLOR)
        img2 = cv2.imdecode(np.frombuffer(image2.read(), np.uint8), cv2.IMREAD_COLOR)
        
        if img1 is None or img2 is None:
            return jsonify({'error': 'Failed to read one or both images'}), 400
            
        print(f"Image shapes: img1={img1.shape}, img2={img2.shape}")
        
        # Preprocess images
        img1 = preprocess_image(img1)
        img2 = preprocess_image(img2)
        
        # Detect faces
        faces1 = detect_faces(img1)
        faces2 = detect_faces(img2)
        
        print(f"Detected faces: faces1={bool(faces1)}, faces2={bool(faces2)}")
        
        if not faces1 or not faces2:
            return jsonify({'error': 'No faces found in one or both images'}), 400
        
        # Extract features
        features1 = extract_features(img1, faces1)
        features2 = extract_features(img2, faces2)
        
        if features1 is None or features2 is None:
            return jsonify({'error': 'Could not extract features from faces'}), 400
        
        # Compare faces
        scores = compare_faces(features1, features2)
        
        # Determine match based on thresholds
        l2_threshold = 1.128
        cosine_threshold = 0.363
        
        is_match = (scores['l2_score'] <= l2_threshold) and (scores['cosine_score'] >= cosine_threshold)
        
        result = {
            'match': bool(is_match),
            'confidence': {
                'l2_score': scores['l2_score'],
                'cosine_score': scores['cosine_score']
            }
        }
        
        print(f"Comparison result: {result}")

        # Log the request if user is logged in
        if current_user.is_authenticated:
            try:
                request_log = ServiceRequest(
                    user_id=current_user.id,
                    service_type='face-detection',
                    result_data=jsonify(result).get_data(as_text=True) # Store result as JSON string
                )
                db.session.add(request_log)
                db.session.commit()
                print("Face detection request logged for user: ", current_user.username)
            except Exception as log_error:
                print(f"Error logging face detection request: {str(log_error)}")
                db.session.rollback() # Rollback log entry if it fails

        return jsonify(result)
        
    except Exception as e:
        print(f"Error in face detection: {str(e)}")
        # Log the error request if user is logged in
        if current_user.is_authenticated:
             try:
                 request_log = ServiceRequest(
                     user_id=current_user.id,
                     service_type='face-detection',
                     result_data=f'Error: {str(e)}' # Store error message
                 )
                 db.session.add(request_log)
                 db.session.commit()
                 print("Face detection error logged for user: ", current_user.username)
             except Exception as log_error:
                 print(f"Error logging face detection error: {str(log_error)}")
                 db.session.rollback()

        return jsonify({'error': str(e)}), 500

@app.route('/api/voice-clone', methods=['POST'])
@login_required
@cross_origin(origins=["http://localhost:3000", "http://127.0.0.1:3000"], methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def voice_clone():
    if not tts_manager.is_available():
        # Log error if user is logged in and TTS is unavailable
        if current_user.is_authenticated:
            try:
                request_log = ServiceRequest(
                    user_id=current_user.id,
                    service_type='text-to-speech',
                    result_data='Error: TTS model not available'
                )
                db.session.add(request_log)
                db.session.commit()
                print("TTS unavailable error logged for user: ", current_user.username)
            except Exception as log_error:
                print(f"Error logging TTS unavailable error: {str(log_error)}")
                db.session.rollback()

        return jsonify({
            'error': 'TTS model not available. Please try again in a few moments or contact support if the issue persists.',
            'details': 'The text-to-speech model failed to initialize. This could be due to missing model files or insufficient system resources.'
        }), 503
        
    try:
        # Get text to convert to speech
        text_to_speak = request.form.get('text', '').strip()
        voice_option = request.form.get('voice', 'af_heart')

        if not text_to_speak:
            return jsonify({'error': 'No text provided'}), 400
            
        # Create temporary file for output (MP3 format)
        output_path = tempfile.mktemp(suffix='.mp3')
        
        try:
            # Generate speech
            tts_manager.generate_speech(text_to_speak, output_path, voice=voice_option)
        except Exception as tts_error:
            print(f"Error during TTS generation: {str(tts_error)}")
            if os.path.exists(output_path):
                os.unlink(output_path)

            # Log TTS generation error if user is logged in
            if current_user.is_authenticated:
                 try:
                     request_log = ServiceRequest(
                         user_id=current_user.id,
                         service_type='text-to-speech',
                         result_data=f'Error: {str(tts_error)}'
                     )
                     db.session.add(request_log)
                     db.session.commit()
                     print("TTS generation error logged for user: ", current_user.username)
                 except Exception as log_error:
                     print(f"Error logging TTS generation error: {str(log_error)}")
                     db.session.rollback()

            # Provide more helpful error messages
            error_message = "Failed to generate speech"
            if "TTS model is not available" in str(tts_error):
                error_message = "TTS service is currently unavailable. Please try again later."
            elif "Text cannot be empty" in str(tts_error):
                error_message = "Please enter some text to convert to speech."
            elif "Text is too long" in str(tts_error):
                error_message = "Text is too long. Please use shorter text (max 1000 characters)."
            elif "voice parameter failed" in str(tts_error).lower():
                error_message = "Voice selection issue. Please try with a different voice option."
            else:
                error_message = f"TTS generation failed: {str(tts_error)}"

            return jsonify({
                'error': error_message,
                'details': str(tts_error)
            }), 500
        
        # Check if the file actually exists and get its real extension
        actual_file_path = output_path
        file_extension = 'mp3'
        
        if not os.path.exists(output_path):
            # If MP3 conversion failed, check for WAV file
            wav_path = output_path.replace('.mp3', '.wav')
            if os.path.exists(wav_path):
                actual_file_path = wav_path
                file_extension = 'wav'
            else:
                raise Exception("Generated audio file not found")
        
        # Read the generated audio and encode as base64
        with open(actual_file_path, 'rb') as f:
            audio_data = f.read()
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            
        # Get file info for download
        file_size = len(audio_data)
        
        # Clean up temporary files
        if os.path.exists(actual_file_path):
            os.unlink(actual_file_path)
        # Also clean up the original output path if it's different
        if actual_file_path != output_path and os.path.exists(output_path):
            os.unlink(output_path)

        # Log the successful request if user is logged in
        if current_user.is_authenticated:
             try:
                 request_log = ServiceRequest(
                     user_id=current_user.id,
                     service_type='text-to-speech',
                     result_data=f'Text: {text_to_speak[:100]}..., Voice: {voice_option}' # Log first 100 chars and voice
                 )
                 db.session.add(request_log)
                 db.session.commit()
                 print("Text to speech request logged for user: ", current_user.username)
             except Exception as log_error:
                 print(f"Error logging text to speech request: {str(log_error)}")
                 db.session.rollback()

        return jsonify({
            'audio': audio_base64,
            'success': True,
            'download_info': {
                'filename': f'tts_audio_{datetime.now().strftime("%Y%m%d_%H%M%S")}.{file_extension}',
                'size': file_size,
                'format': file_extension.upper()
            }
        })
            
    except Exception as e:
        print(f"Error in text-to-speech: {str(e)}")
        # Log the general error request if user is logged in
        if current_user.is_authenticated:
             try:
                 request_log = ServiceRequest(
                     user_id=current_user.id,
                     service_type='text-to-speech',
                     result_data=f'Error: {str(e)}'
                 )
                 db.session.add(request_log)
                 db.session.commit()
                 print("Text to speech general error logged for user: ", current_user.username)
             except Exception as log_error:
                 print(f"Error logging text to speech general error: {str(log_error)}")
                 db.session.rollback()

        return jsonify({
            'error': 'Failed to process text-to-speech request',
            'details': str(e)
        }), 500

# Add a new endpoint specifically for TTS
@app.route('/api/tts', methods=['POST'])
@login_required
@cross_origin(origins=["http://localhost:3000", "http://127.0.0.1:3000"], methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def text_to_speech():
    # This is an alias for the voice-clone endpoint for better API naming
    return voice_clone()

# Add a health check endpoint
@app.route('/api/health', methods=['GET'])
@cross_origin(origins="*", methods=["GET", "OPTIONS"], supports_credentials=False)
def health_check():
    return jsonify({
        'status': 'ok',
        'tts_available': tts_manager.is_available(),
        'face_detection_available': face_detector is not None,
        'face_recognition_available': face_recognizer is not None,
        'emotion_detection_available': True,  # We have our simplified emotion detection
        'email_service_available': email_password is not None,
        'email_password_length': len(email_password) if email_password else 0
    })

@app.route('/api/test-emotion', methods=['GET'])
@cross_origin(origins="http://localhost:3000", methods=["GET", "OPTIONS"], supports_credentials=True)
def test_emotion():
    """Test endpoint to verify emotion detection is working with new logic"""
    # Create a simple test image (neutral gray)
    test_image = np.full((100, 100, 3), 128, dtype=np.uint8)  # 128 is middle gray
    result = detect_emotion(test_image)
    return jsonify({
        'test_result': result,
        'message': 'This tests the emotion detection with a neutral gray image'
    })

@app.route('/api/contact', methods=['POST'])
@cross_origin(origins="*", methods=["POST", "OPTIONS"], supports_credentials=False)
def contact():
    try:
        # Check if email is configured
        if not email_password:
            return jsonify({
                'error': 'Email service is not configured. Please contact the administrator.',
                'details': 'Email credentials not found'
            }), 503

        data = request.json
        name = data.get('name')
        email = data.get('email')
        message = data.get('message')

        if not all([name, email, message]):
            return jsonify({'error': 'All fields are required'}), 400

        # Validate email format
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return jsonify({'error': 'Please enter a valid email address'}), 400

        # Create email message
        msg = Message(
            subject=f'New Contact Form Submission from {name}',
            recipients=['amir.gheysarbeygi@gmail.com'],  # Send to your email
            body=f'''
            Name: {name}
            Email: {email}
            
            Message:
            {message}
            ''',
            reply_to=email  # Set reply-to as the sender's email
        )

        # Send email
        mail.send(msg)
        print(f"Contact form email sent successfully from {email}")

        return jsonify({
            'success': True,
            'message': 'Your message has been sent successfully!'
        })

    except Exception as e:
        print(f"Error sending contact form: {str(e)}")
        return jsonify({
            'error': 'Failed to send message',
            'details': str(e)
        }), 500

@app.route('/api/signup', methods=['POST'])
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def signup():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not all([username, email, password]):
        return jsonify({'error': 'All fields are required'}), 400

    # Check if user already exists
    existing_user = User.query.filter_by(username=username).first()
    if existing_user:
        return jsonify({'error': 'Username already exists'}), 409

    existing_email = User.query.filter_by(email=email).first()
    if existing_email:
        return jsonify({'error': 'Email already exists'}), 409

    new_user = User(username=username, email=email)
    new_user.set_password(password)

    db.session.add(new_user)
    db.session.commit()

    return jsonify({'message': 'User created successfully!'}), 201

@app.route('/api/login', methods=['POST'])
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not all([username, password]):
        return jsonify({'error': 'Username and password are required'}), 400

    user = User.query.filter_by(username=username).first()

    if user and user.check_password(password):
        login_user(user, remember=True) # Log in the user using Flask-Login with remember=True
        return jsonify({'message': 'Login successful!', 'user': {'username': user.username, 'email': user.email}}), 200
    else:
        return jsonify({'error': 'Invalid username or password'}), 401

@app.route('/api/logout', methods=['POST'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def logout():
    logout_user() # Log out the user using Flask-Login
    return jsonify({'message': 'Logout successful!'}), 200

@app.route('/api/current_user', methods=['GET'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["GET", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def get_current_user():
    return jsonify({'user': {'username': current_user.username, 'email': current_user.email}}), 200

@app.route('/api/refresh_session', methods=['POST'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["POST", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def refresh_session():
    # Simply return the current user - Flask-Login will handle session refresh
    return jsonify({'user': {'username': current_user.username, 'email': current_user.email}}), 200

# New endpoint to get user's service request history
@app.route('/api/history', methods=['GET'])
@login_required
@cross_origin(origins="http://localhost:3000", methods=["GET", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def get_request_history():
    """Endpoint to fetch the service request history for the logged-in user."""
    try:
        # Query ServiceRequest entries for the current user, ordered by timestamp
        requests = ServiceRequest.query.filter_by(user_id=current_user.id).order_by(ServiceRequest.timestamp.desc()).all()

        # Prepare the data for JSON response
        history_data = []
        for req in requests:
            history_data.append({
                'id': req.id,
                'service_type': req.service_type,
                'timestamp': req.timestamp.isoformat(), # Format timestamp as ISO string
                'result_data': req.result_data # Include the result data
            })

        return jsonify(history_data), 200

    except Exception as e:
        print(f"Error fetching request history: {str(e)}")
        return jsonify({'error': 'Failed to fetch request history', 'details': str(e)}), 500

# Usage statistics for current user
@app.route('/api/history/stats', methods=['GET'])
@login_required
@cross_origin(origins=["http://localhost:3000", "http://127.0.0.1:3000"], methods=["GET", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def get_request_history_stats():
    try:
        # Fetch all user requests
        requests = ServiceRequest.query.filter_by(user_id=current_user.id).order_by(ServiceRequest.timestamp.desc()).all()

        total_requests = len(requests)
        by_service = {}
        last_7_days = 0
        recent = []

        from datetime import datetime, timedelta
        seven_days_ago = datetime.utcnow() - timedelta(days=7)

        for req in requests:
            by_service[req.service_type] = by_service.get(req.service_type, 0) + 1
            if req.timestamp >= seven_days_ago:
                last_7_days += 1
            if len(recent) < 10:
                recent.append({
                    'id': req.id,
                    'service_type': req.service_type,
                    'timestamp': req.timestamp.isoformat(),
                    'preview': (req.result_data or '')[:160]
                })

        # Convert service counts to list for frontend
        service_breakdown = [
            { 'service_type': k, 'count': v }
            for k, v in sorted(by_service.items(), key=lambda x: x[0])
        ]

        return jsonify({
            'total_requests': total_requests,
            'requests_last_7_days': last_7_days,
            'service_breakdown': service_breakdown,
            'recent_requests': recent
        }), 200

    except Exception as e:
        print(f"Error computing request history stats: {str(e)}")
        return jsonify({'error': 'Failed to compute history statistics', 'details': str(e)}), 500

@app.route('/api/reports/today', methods=['GET'])
@login_required
@cross_origin(origins=["http://localhost:3000", "http://127.0.0.1:3000"], methods=["GET", "OPTIONS"], supports_credentials=True, allow_headers=["Content-Type", "Authorization"])
def get_today_requests_report():
    try:
        # Compute start of today (UTC)
        start_of_today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        # Query today's requests for current user
        todays_requests = ServiceRequest.query \
            .filter(ServiceRequest.user_id == current_user.id) \
            .filter(ServiceRequest.timestamp >= start_of_today) \
            .order_by(ServiceRequest.timestamp.desc()) \
            .all()

        # Aggregate
        by_service = {}
        recent = []
        for req in todays_requests:
            by_service[req.service_type] = by_service.get(req.service_type, 0) + 1
            recent.append({
                'id': req.id,
                'service_type': req.service_type,
                'timestamp': req.timestamp.isoformat(),
                # Only show a safe preview, redact sensitive content by truncation
                'preview': (req.result_data or '')[:160]
            })

        service_breakdown = [
            { 'service_type': k, 'count': v }
            for k, v in sorted(by_service.items(), key=lambda x: x[0])
        ]

        return jsonify({
            'total_requests_today': len(todays_requests),
            'service_breakdown': service_breakdown,
            'recent_requests': recent
        }), 200

    except Exception as e:
        print(f"Error computing today's requests report: {str(e)}")
        return jsonify({'error': "Failed to compute today's requests", 'details': str(e)}), 500

@app.route('/reports/today', methods=['GET'])
@login_required
def today_requests_page():
    try:
        # Server-render a user-friendly page using inline template
        start_of_today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        todays_requests = ServiceRequest.query \
            .filter(ServiceRequest.user_id == current_user.id) \
            .filter(ServiceRequest.timestamp >= start_of_today) \
            .order_by(ServiceRequest.timestamp.desc()) \
            .all()

        by_service = {}
        for req in todays_requests:
            by_service[req.service_type] = by_service.get(req.service_type, 0) + 1

        # Prepare data for nicer visuals
        service_items = [
            { 'service_type': st, 'count': ct }
            for st, ct in sorted(by_service.items(), key=lambda kv: kv[1], reverse=True)
        ]
        chart_max = max([item['count'] for item in service_items], default=1)

        recent_items = [
            {
                'id': req.id,
                'service_type': req.service_type,
                'timestamp': req.timestamp.isoformat(),
                'preview': (req.result_data or '')[:200]
            }
            for req in todays_requests[:10]  # Show only first 10 initially
        ]

        html_template = """
<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
    <title>Today's Activity</title>
    <style>
      :root { --fg:#0f172a; --muted:#64748b; --border:#e2e8f0; --bg:#f8fafc; --card:#ffffff; --accent:#6366f1; }
      * { box-sizing: border-box; }
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; margin: 24px; color: var(--fg); background: var(--bg); }
      h1 { font-size: 26px; margin: 0 0 6px; }
      h2 { font-size: 18px; margin: 18px 0 8px; }
      .muted { color: var(--muted); }
      .header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
      .pill { display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px; border: 1px solid var(--border); border-radius: 999px; background: #fff; font-size: 12px; color: var(--muted); }
      .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 16px; }
      @media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
      .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin: 12px 0 16px; }
      .card { border: 1px solid var(--border); border-radius: 12px; padding: 14px; background: var(--card); box-shadow: 0 1px 2px rgba(2,6,23,0.04); }
      .stat { display:flex; align-items:center; justify-content: space-between; }
      .stat .value { font-size: 28px; font-weight: 800; letter-spacing: -0.02em; }
      .stat .label { color: var(--muted); font-size: 12px; }
      .list { display: grid; gap: 10px; }
      .item { border: 1px solid var(--border); border-radius: 10px; padding: 12px; background: var(--card); display: grid; grid-template-columns: 1fr auto; gap: 8px; }
      .badge { display:inline-flex; align-items:center; gap:6px; padding: 4px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }
      .badge.ed { background: #ecfeff; color: #0e7490; }
      .badge.fd { background: #f0fdf4; color: #15803d; }
      .badge.tts { background: #eef2ff; color: #4338ca; }
      .badge.other { background: #fefce8; color: #a16207; }
      .time { color: var(--muted); font-size: 12px; }
      .preview { max-width: 100%; white-space: pre-wrap; word-break: break-word; color: #111827; background: #f8fafc; border: 1px dashed var(--border); border-radius: 8px; padding: 8px; }
      .bar { height: 10px; background: #eef2ff; border-radius: 999px; overflow: hidden; }
      .bar > span { display:block; height:100%; background: var(--accent); border-radius: 999px; }
      .service-row { display:grid; grid-template-columns: 1fr auto; gap: 10px; align-items:center; }
      .footer { margin-top: 20px; font-size: 12px; color: var(--muted); }
      .more-btn { margin-top: 16px; padding: 8px 16px; background: var(--accent); color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; }
      .more-btn:hover { background: #4f46e5; }
      .more-btn:disabled { background: #9ca3af; cursor: not-allowed; }
      .hidden { display: none; }
    </style>
  </head>
  <body>
    <div class=\"header\">
      <div>
        <h1>Today's Activity</h1>
        <div class=\"muted\">Only safe previews are shown. Sensitive inputs are redacted.</div>
      </div>
      <div class=\"pill\">UTC · {{ now }}</div>
    </div>

    <div class=\"grid\">
      <section>
        <div class=\"cards\">
          <div class=\"card\">
            <div class=\"stat\">
              <div>
                <div class=\"label\">Total Today</div>
                <div class=\"value\">{{ total }}</div>
              </div>
            </div>
          </div>
          <div class=\"card\">
            <div class=\"stat\">
              <div>
                <div class=\"label\">Unique Services</div>
                <div class=\"value\">{{ unique_services }}</div>
              </div>
            </div>
          </div>
        </div>

        <h2>By Service</h2>
        <div class=\"card\" style=\"padding: 14px;\">
          <div class=\"list\">
            {% if service_items|length == 0 %}
              <div class=\"muted\">No activity yet today.</div>
            {% else %}
              {% for s in service_items %}
              <div class=\"service-row\">
                <div>
                  <div style=\"display:flex; align-items:center; justify-content: space-between; gap:8px;\">
                    <div style=\"font-weight:600;\">{{ s.service_type }}</div>
                    <div class=\"muted\">{{ s.count }}</div>
                  </div>
                  <div class=\"bar\"><span style=\"width: {{ (100 * s.count / chart_max)|round(0, 'floor') }}%;\"></span></div>
                </div>
              </div>
              {% endfor %}
            {% endif %}
          </div>
        </div>
      </section>

      <section>
        <h2>Recent (redacted)</h2>
        <div class=\"list\">
          {% if recent_items|length == 0 %}
            <div class=\"muted\">Nothing yet today.</div>
          {% else %}
            {% for r in recent_items %}
            <div class=\"item\">
              <div>
                {% set cls = 'other' %}
                {% if r.service_type == 'emotion-detection' %}{% set cls = 'ed' %}{% endif %}
                {% if r.service_type == 'face-detection' %}{% set cls = 'fd' %}{% endif %}
                {% if r.service_type == 'text-to-speech' %}{% set cls = 'tts' %}{% endif %}
                <div style=\"display:flex; align-items:center; gap:8px; flex-wrap: wrap;\">
                  <span class=\"badge {{ cls }}\">{{ r.service_type }}</span>
                  <span class=\"time\">{{ r.timestamp }}</span>
                </div>
                <div class=\"preview\" style=\"margin-top:8px;\">{{ r.preview }}</div>
              </div>
              <div class=\"muted\">#{{ r.id }}</div>
            </div>
            {% endfor %}
          {% endif %}
        </div>
        {% if total > 10 %}
        <div style=\"text-align: center;\">
          <button class=\"more-btn\" onclick=\"loadMore()\" id=\"moreBtn\">More</button>
        </div>
        {% endif %}
      </section>
    </div>

    <div class=\"footer\">Showing recent items from today. Previews are truncated to 200 characters.</div>

    <script>
      let visibleCount = 10;
      const totalItems = {{ total }};
      
      async function loadMore() {
        const btn = document.getElementById('moreBtn');
        if (!btn) return;
        
        btn.disabled = true;
        btn.textContent = 'Loading...';
        
        try {
          const response = await fetch('/api/reports/today', {
            method: 'GET',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' }
          });
          
          if (!response.ok) throw new Error('Failed to fetch more data');
          
          const data = await response.json();
          const newItems = data.recent_requests.slice(visibleCount, visibleCount + 10);
          
          if (newItems.length === 0) {
            btn.style.display = 'none';
            return;
          }
          
          const list = document.querySelector('.list');
          newItems.forEach(item => {
            const cls = item.service_type === 'emotion-detection' ? 'ed' : 
                       item.service_type === 'face-detection' ? 'fd' : 
                       item.service_type === 'text-to-speech' ? 'tts' : 'other';
            
            const itemDiv = document.createElement('div');
            itemDiv.className = 'item';
            itemDiv.innerHTML = `
              <div>
                <div style=\"display:flex; align-items:center; gap:8px; flex-wrap: wrap;\">
                  <span class=\"badge ${cls}\">${item.service_type}</span>
                  <span class=\"time\">${item.timestamp}</span>
                </div>
                <div class=\"preview\" style=\"margin-top:8px;\">${item.preview || 'No additional details available.'}</div>
              </div>
              <div class=\"muted\">#${item.id}</div>
            `;
            list.appendChild(itemDiv);
          });
          
          visibleCount += newItems.length;
          
          if (visibleCount >= totalItems) {
            btn.style.display = 'none';
          } else {
            btn.disabled = false;
            btn.textContent = 'More';
          }
        } catch (error) {
          console.error('Error loading more:', error);
          btn.disabled = false;
          btn.textContent = 'More';
        }
      }
    </script>
  </body>
</html>
"""

        return render_template_string(
            html_template,
            total=len(todays_requests),
            unique_services=len(by_service.keys()),
            service_items=service_items,
            chart_max=chart_max,
            recent_items=recent_items,
            now=datetime.utcnow().strftime('%Y-%m-%d %H:%M')
        )
    except Exception as e:
        print(f"Error rendering today's requests page: {str(e)}")
        return "Failed to render today's requests page.", 500

if __name__ == '__main__':
    app.run(debug=False)