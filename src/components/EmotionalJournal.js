import React, { useState, useRef, useEffect } from 'react';
import {
  Container,
  Typography,
  Box,
  Grid,
  Paper,
  Button,
  CircularProgress,
  useTheme as useMuiTheme,
  TextField,
  Card,
  CardContent,
  Chip,
  Snackbar,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from '@mui/material';
import { motion, AnimatePresence } from 'framer-motion';
import CameraAltIcon from '@mui/icons-material/CameraAlt';
import SaveIcon from '@mui/icons-material/Save';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import HistoryIcon from '@mui/icons-material/History';
import MoodIcon from '@mui/icons-material/Mood';
import CircularProgressWithLabel from './ui/CircularProgressWithLabel';

const MotionPaper = motion(Paper);
const MotionCard = motion(Card);

// Emotion-based prompts (keys aligned with backend FER output)
const emotionPrompts = {
  happy: "You seem happy today! What's making you smile? What brought joy to your day?",
  sad: "I notice you might be feeling down. What's on your mind? How can you take care of yourself today?",
  angry: "It looks like you might be feeling frustrated or angry. What's bothering you? How can you work through these feelings?",
  surprise: "You seem surprised! What unexpected thing happened today? How did it make you feel?",
  fear: "I sense some worry or fear. What's concerning you? Remember, it's okay to feel this way.",
  disgust: "Something seems to be bothering you. What's on your mind? How can you address these feelings?",
  neutral: "You have a calm, thoughtful expression. What's been on your mind lately? How are you feeling today?"
};

// Emotion colors and icons (keys aligned with backend FER output)
const emotionStyles = {
  happy: { color: '#4CAF50', icon: '😊', bgColor: 'rgba(76, 175, 80, 0.1)' },
  sad: { color: '#2196F3', icon: '😢', bgColor: 'rgba(33, 150, 243, 0.1)' },
  angry: { color: '#F44336', icon: '😠', bgColor: 'rgba(244, 67, 54, 0.1)' },
  surprise: { color: '#FF9800', icon: '😲', bgColor: 'rgba(255, 152, 0, 0.1)' },
  fear: { color: '#9C27B0', icon: '😨', bgColor: 'rgba(156, 39, 176, 0.1)' },
  disgust: { color: '#795548', icon: '🤢', bgColor: 'rgba(121, 85, 72, 0.1)' },
  neutral: { color: '#607D8B', icon: '😐', bgColor: 'rgba(96, 125, 139, 0.1)' }
};

function EmotionalJournal() {
  const [capturedImage, setCapturedImage] = useState(null);
  const [emotionResult, setEmotionResult] = useState(null);
  const [journalText, setJournalText] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [journalEntries, setJournalEntries] = useState([]);
  const [cameraReady, setCameraReady] = useState(false);
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'success',
  });

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const audioRef = useRef(null);
  const [stream, setStream] = useState(null);

  // Initialize camera
  useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach(track => track.stop());
      }
    };
  }, [stream]);

  const startCamera = async () => {
    try {
      setCameraReady(false);

      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: 'user'
        }
      });
      setStream(mediaStream);

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;

        // Set up event listeners
        const video = videoRef.current;

        const handleLoadedMetadata = () => {
          console.log('Video metadata loaded');
          console.log('Video dimensions:', video.videoWidth, 'x', video.videoHeight);
          if (video.videoWidth > 0 && video.videoHeight > 0) {
            setCameraReady(true);
          }
        };

        const handleCanPlay = () => {
          console.log('Video can play');
          if (video.videoWidth > 0 && video.videoHeight > 0) {
            setCameraReady(true);
          }
        };

        const handleLoadedData = () => {
          console.log('Video data loaded');
          if (video.videoWidth > 0 && video.videoHeight > 0) {
            setCameraReady(true);
          }
        };

        video.onloadedmetadata = handleLoadedMetadata;
        video.oncanplay = handleCanPlay;
        video.onloadeddata = handleLoadedData;

        // Explicitly attempt to start playback
        const startPlayback = async () => {
          try {
            await video.play();
            console.log('Video playback started');
            if (video.videoWidth > 0 && video.videoHeight > 0) {
              setCameraReady(true);
            }
          } catch (e) {
            console.log('Video.play() was blocked or failed:', e);
          }
        };
        startPlayback();

        // Simple approach: enable camera after a short delay
        setTimeout(() => {
          console.log('Checking video status after delay...');
          console.log('Video dimensions:', video.videoWidth, 'x', video.videoHeight);
          console.log('Video readyState:', video.readyState);

          if (video.videoWidth > 0 && video.videoHeight > 0) {
            console.log('Enabling camera - video is ready');
            setCameraReady(true);
          } else {
            console.log('Video not ready, trying again...');
            // Try one more time after another second
            setTimeout(() => {
              if (video.videoWidth > 0 && video.videoHeight > 0) {
                console.log('Enabling camera on second attempt');
                setCameraReady(true);
              } else {
                console.log('Camera failed to load');
                setSnackbar({
                  open: true,
                  message: 'Camera failed to load. Please check permissions and try again.',
                  severity: 'error',
                });
              }
            }, 1000);
          }
        }, 1000);
      }
    } catch (error) {
      console.error('Error accessing camera:', error);
      setSnackbar({
        open: true,
        message: 'Could not access camera. Please check permissions and try again.',
        severity: 'error',
      });
      setCameraReady(false);
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
      setCameraReady(false);
    }
  };

  const capturePhoto = () => {
    if (videoRef.current && canvasRef.current) {
      const canvas = canvasRef.current;
      const video = videoRef.current;
      const context = canvas.getContext('2d');

      // Check if video is ready
      if (video.readyState !== 4) {
        console.log('Video not ready, readyState:', video.readyState);
        setSnackbar({
          open: true,
          message: 'Camera not ready. Please wait a moment and try again.',
          severity: 'error',
        });
        return;
      }

      // Set canvas dimensions to match video
      const videoWidth = video.videoWidth || video.clientWidth;
      const videoHeight = video.videoHeight || video.clientHeight;

      console.log('Video dimensions:', videoWidth, 'x', videoHeight);
      console.log('Video readyState:', video.readyState);

      if (videoWidth === 0 || videoHeight === 0) {
        console.log('Invalid video dimensions');
        setSnackbar({
          open: true,
          message: 'Invalid video dimensions. Please try again.',
          severity: 'error',
        });
        return;
      }

      canvas.width = videoWidth;
      canvas.height = videoHeight;

      // Draw the video frame to canvas
      context.drawImage(video, 0, 0, videoWidth, videoHeight);

      // Convert to JPEG with high quality
      const imageData = canvas.toDataURL('image/jpeg', 0.9);
      console.log('Captured image data length:', imageData.length);

      if (imageData.length < 100) {
        console.log('Image data too small, likely invalid');
        setSnackbar({
          open: true,
          message: 'Failed to capture image. Please try again.',
          severity: 'error',
        });
        return;
      }

      setCapturedImage(imageData);
      stopCamera();
    }
  };

  const detectEmotion = async () => {
    if (!capturedImage) return;

    setLoading(true);
    try {
      console.log('Starting emotion detection with image data length:', capturedImage.length);

      // Convert data URL to blob properly
      const response = await fetch(capturedImage);
      const blob = await response.blob();

      console.log('Blob size:', blob.size, 'Blob type:', blob.type);

      // Create a new File object with proper MIME type
      const file = new File([blob], 'captured_image.jpg', { type: 'image/jpeg' });

      console.log('File size:', file.size, 'File type:', file.type);

      const formData = new FormData();
      formData.append('image', file);

      const result = await fetch(`${process.env.REACT_APP_API_URL}api/emotion-detection`, {
        method: 'POST',
        body: formData,
        credentials: 'include',
      });

      const data = await result.json();

      if (!result.ok) {
        throw new Error(data.error || 'Failed to detect emotion');
      }

      setEmotionResult(data);
      setJournalText(''); // Clear previous text

      setSnackbar({
        open: true,
        message: `Emotion detected: ${data.emotion} (${Math.round(data.confidence * 100)}% confidence)`,
        severity: 'success',
      });

    } catch (error) {
      console.error('Error detecting emotion:', error);
      setSnackbar({
        open: true,
        message: error.message || 'Failed to detect emotion',
        severity: 'error',
      });
    } finally {
      setLoading(false);
    }
  };

  const saveJournalEntry = async () => {
    if (!emotionResult || !journalText.trim()) {
      setSnackbar({
        open: true,
        message: 'Please write something in your journal entry',
        severity: 'error',
      });
      return;
    }

    setSaving(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL}api/journal/entry`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({
          emotion: emotionResult.emotion,
          emotion_confidence: emotionResult.confidence,
          entry_text: journalText.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to save journal entry');
      }

      setSnackbar({
        open: true,
        message: 'Journal entry saved successfully!',
        severity: 'success',
      });

      // Reset form
      setCapturedImage(null);
      setEmotionResult(null);
      setJournalText('');

    } catch (error) {
      console.error('Error saving journal entry:', error);
      setSnackbar({
        open: true,
        message: error.message || 'Failed to save journal entry',
        severity: 'error',
      });
    } finally {
      setSaving(false);
    }
  };

  const readJournalEntry = async () => {
    if (!journalText.trim()) return;

    setPlaying(true);
    try {
      const formData = new FormData();
      formData.append('text', journalText);
      formData.append('voice', 'af_heart'); // Use a warm voice for journal reading

      const response = await fetch(`${process.env.REACT_APP_API_URL}api/tts`, {
        method: 'POST',
        body: formData,
        credentials: 'include',
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to generate speech');
      }

      // Create audio element and play
      const audio = new Audio(`data:audio/wav;base64,${data.audio}`);
      audioRef.current = audio;

      audio.onended = () => setPlaying(false);
      audio.onerror = () => {
        setPlaying(false);
        setSnackbar({
          open: true,
          message: 'Error playing audio',
          severity: 'error',
        });
      };

      await audio.play();

    } catch (error) {
      console.error('Error reading journal entry:', error);
      setSnackbar({
        open: true,
        message: error.message || 'Failed to read journal entry',
        severity: 'error',
      });
      setPlaying(false);
    }
  };

  const stopReading = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setPlaying(false);
    }
  };

  const fetchJournalHistory = async () => {
    try {
      const response = await fetch(`${process.env.REACT_APP_API_URL}api/journal/entries`, {
        method: 'GET',
        credentials: 'include',
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch journal entries');
      }

      setJournalEntries(data.entries);
      setShowHistory(true);

    } catch (error) {
      console.error('Error fetching journal history:', error);
      setSnackbar({
        open: true,
        message: error.message || 'Failed to fetch journal history',
        severity: 'error',
      });
    }
  };

  const handleCloseSnackbar = () => {
    setSnackbar(prev => ({ ...prev, open: false }));
  };

  const resetForm = () => {
    setCapturedImage(null);
    setEmotionResult(null);
    setJournalText('');
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <MotionPaper
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        sx={{
          p: 4,
          borderRadius: 4,
          boxShadow: 6,
          background: 'linear-gradient(135deg, rgba(200, 220, 255, 0.5) 0%, rgba(200, 220, 255, 0.3) 100%)',
        }}
      >
        <Box sx={{ textAlign: 'center', mb: 4 }}>
          <Typography variant="h4" component="h1" gutterBottom sx={{ fontWeight: 700 }}>
            Emotional Journal
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Capture your emotions and reflect on your day with AI-powered insights
          </Typography>
        </Box>

        <Grid container spacing={4}>
          {/* Camera Section */}
          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <CameraAltIcon color="primary" />
                  Capture Your Emotion
                </Typography>

                {!capturedImage ? (
                  <Box sx={{ textAlign: 'center', py: 4 }}>
                    {!stream ? (
                      <Button
                        variant="contained"
                        startIcon={<CameraAltIcon />}
                        onClick={startCamera}
                        size="large"
                        sx={{ mb: 2 }}
                      >
                        Start Camera
                      </Button>
                    ) : (
                      <Box>
                        <Box sx={{ position: 'relative', mb: 2 }}>
                          <video
                            ref={videoRef}
                            autoPlay
                            playsInline
                            style={{ width: '100%', maxWidth: '400px', borderRadius: '8px' }}
                          />
                          <canvas ref={canvasRef} style={{ display: 'none' }} />
                        </Box>
                        <Button
                          variant="contained"
                          color="primary"
                          onClick={capturePhoto}
                          disabled={!cameraReady}
                          sx={{ mr: 1 }}
                        >
                          {cameraReady ? 'Capture Photo' : 'Camera Loading...'}
                        </Button>
                        <Button
                          variant="outlined"
                          onClick={stopCamera}
                          sx={{ mr: 1 }}
                        >
                          Cancel
                        </Button>
                        {!cameraReady && (
                          <Button
                            variant="outlined"
                            color="secondary"
                            onClick={startCamera}
                          >
                            Retry Camera
                          </Button>
                        )}
                      </Box>
                    )}
                  </Box>
                ) : (
                  <Box sx={{ textAlign: 'center' }}>
                    <img
                      src={capturedImage}
                      alt="Captured"
                      style={{
                        width: '100%',
                        maxWidth: '400px',
                        borderRadius: '8px',
                        marginBottom: '16px'
                      }}
                    />
                    <Box>
                      <Button
                        variant="contained"
                        color="primary"
                        onClick={detectEmotion}
                        disabled={loading}
                        startIcon={loading ? <CircularProgress size={20} /> : <MoodIcon />}
                        sx={{ mr: 1 }}
                      >
                        {loading ? 'Detecting...' : 'Detect Emotion'}
                      </Button>
                      <Button
                        variant="outlined"
                        onClick={resetForm}
                      >
                        Retake
                      </Button>
                    </Box>
                  </Box>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Emotion Result & Journal Section */}
          <Grid item xs={12} md={6}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Your Emotional State
                </Typography>

                {emotionResult ? (
                  <AnimatePresence>
                    <MotionCard
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      sx={{
                        mb: 3,
                        background: emotionStyles[emotionResult.emotion]?.bgColor || 'rgba(96, 125, 139, 0.1)',
                        border: `2px solid ${emotionStyles[emotionResult.emotion]?.color || '#607D8B'}`,
                      }}
                    >
                      <CardContent sx={{ textAlign: 'center' }}>
                        <Typography variant="h2" sx={{ mb: 1 }}>
                          {emotionStyles[emotionResult.emotion]?.icon || '😐'}
                        </Typography>
                        <Typography variant="h5" sx={{
                          color: emotionStyles[emotionResult.emotion]?.color || '#607D8B',
                          fontWeight: 700,
                          mb: 1
                        }}>
                          {emotionResult.emotion.charAt(0).toUpperCase() + emotionResult.emotion.slice(1)}
                        </Typography>
                        <CircularProgressWithLabel
                          value={emotionResult.confidence * 100}
                          color={emotionStyles[emotionResult.emotion]?.color || '#607D8B'}
                        />
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
                          {emotionPrompts[emotionResult.emotion] || 'How are you feeling today?'}
                        </Typography>
                      </CardContent>
                    </MotionCard>
                  </AnimatePresence>
                ) : (
                  <Box sx={{ textAlign: 'center', py: 4 }}>
                    <Typography variant="body1" color="text.secondary">
                      Capture a photo to detect your emotion and start your journal entry
                    </Typography>
                  </Box>
                )}

                {emotionResult && (
                  <Box sx={{ mt: 3 }}>
                    <TextField
                      fullWidth
                      multiline
                      rows={6}
                      label="Journal Entry"
                      placeholder={emotionPrompts[emotionResult.emotion] || 'How are you feeling today?'}
                      value={journalText}
                      onChange={(e) => setJournalText(e.target.value)}
                      sx={{ mb: 2 }}
                    />

                    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                      <Button
                        variant="contained"
                        startIcon={<SaveIcon />}
                        onClick={saveJournalEntry}
                        disabled={saving || !journalText.trim()}
                        color="primary"
                      >
                        {saving ? <CircularProgress size={20} /> : 'Save Entry'}
                      </Button>

                      <Button
                        variant="outlined"
                        startIcon={playing ? <StopIcon /> : <PlayArrowIcon />}
                        onClick={playing ? stopReading : readJournalEntry}
                        disabled={!journalText.trim()}
                        color="secondary"
                      >
                        {playing ? 'Stop' : 'Read Aloud'}
                      </Button>
                    </Box>
                  </Box>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* Action Buttons */}
        <Box sx={{ textAlign: 'center', mt: 4 }}>
          <Button
            variant="outlined"
            startIcon={<HistoryIcon />}
            onClick={fetchJournalHistory}
            sx={{ mr: 2 }}
          >
            View History
          </Button>
        </Box>

        {/* Journal History Dialog */}
        <Dialog
          open={showHistory}
          onClose={() => setShowHistory(false)}
          maxWidth="md"
          fullWidth
        >
          <DialogTitle>Your Journal History</DialogTitle>
          <DialogContent>
            {journalEntries.length === 0 ? (
              <Typography color="text.secondary" sx={{ textAlign: 'center', py: 4 }}>
                No journal entries yet. Start writing your first entry!
              </Typography>
            ) : (
              <Box sx={{ maxHeight: '400px', overflowY: 'auto' }}>
                {journalEntries.map((entry, index) => (
                  <Card key={entry.id} sx={{ mb: 2 }}>
                    <CardContent>
                      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                        <Chip
                          label={entry.emotion}
                          size="small"
                          sx={{
                            backgroundColor: emotionStyles[entry.emotion]?.bgColor,
                            color: emotionStyles[entry.emotion]?.color,
                            mr: 1
                          }}
                        />
                        <Typography variant="caption" color="text.secondary">
                          {new Date(entry.timestamp).toLocaleString()}
                        </Typography>
                      </Box>
                      <Typography variant="body2">
                        {entry.entry_text}
                      </Typography>
                    </CardContent>
                  </Card>
                ))}
              </Box>
            )}
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setShowHistory(false)}>Close</Button>
          </DialogActions>
        </Dialog>

        <Snackbar
          open={snackbar.open}
          autoHideDuration={6000}
          onClose={handleCloseSnackbar}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
        >
          <Alert onClose={handleCloseSnackbar} severity={snackbar.severity}>
            {snackbar.message}
          </Alert>
        </Snackbar>
      </MotionPaper>
    </Container>
  );
}

export default EmotionalJournal;
