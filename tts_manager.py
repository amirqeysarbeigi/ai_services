import os
import logging
import soundfile as sf
import torch
import numpy as np
from kokoro import KPipeline
from pathlib import Path

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TTSManager:
    def __init__(self):
        self.pipeline = None
        self.pipelines = {}  # Store pipelines for different language codes
        self.initialize()
    
    def initialize(self):
        """Initialize the TTS manager with Kokoro model."""
        try:
            logger.info("Initializing TTS manager with Kokoro...")
            
            # Initialize the pipeline with explicit model path
            model_path = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub", "models--hexgrad--Kokoro-82M")
            logger.info(f"Using model path: {model_path}")
            
            # Check if model exists, if not, try to download it
            if not os.path.exists(model_path):
                logger.warning("TTS model not found in cache. Attempting to download...")
                self._download_model_if_needed()
            
            # Initialize pipelines for different language codes
            language_codes = ['a', 'b']  # American English, British English
            
            for lang_code in language_codes:
                try:
                    logger.info(f"Initializing pipeline for language code '{lang_code}'...")
                    pipeline = KPipeline(
                        lang_code=lang_code,
                        repo_id='hexgrad/Kokoro-82M'
                    )
                    self.pipelines[lang_code] = pipeline
                    logger.info(f"Successfully initialized pipeline for lang_code='{lang_code}'")
                except Exception as lang_error:
                    logger.warning(f"Failed to initialize pipeline for lang_code='{lang_code}': {str(lang_error)}")
            
            # Set default pipeline (American English)
            if 'a' in self.pipelines:
                self.pipeline = self.pipelines['a']
                logger.info("Set default pipeline to American English (lang_code='a')")
            elif self.pipelines:
                # Use any available pipeline as fallback
                self.pipeline = list(self.pipelines.values())[0]
                logger.info("Set fallback pipeline")
            else:
                raise Exception("Failed to initialize any TTS pipeline")
            
            # Test the default pipeline
            self._verify_model()
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS manager: {str(e)}")
            self.pipeline = None
    
    def _download_model_if_needed(self):
        """Download the TTS model if it's not available locally."""
        try:
            logger.info("Attempting to download Kokoro TTS model...")
            
            # Try to initialize a pipeline to trigger download
            pipeline = KPipeline(
                lang_code='a',  # American English
                repo_id='hexgrad/Kokoro-82M'
            )
            
            # Test with a simple text to ensure download completes
            test_text = "Test"
            generator = pipeline(test_text, voice='af_heart')
            
            # Process a few chunks to complete the download
            chunk_count = 0
            for gs, ps, audio_chunk in generator:
                chunk_count += 1
                if chunk_count >= 2:  # Just process a couple of chunks
                    break
            
            logger.info("TTS model download completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download TTS model: {str(e)}")
            logger.error("Please run 'python download_models.py' to download the model manually")
            return False

    def _process_audio_chunk(self, audio_chunk):
        """Process an audio chunk and convert it to numpy array."""
        try:
            if isinstance(audio_chunk, torch.Tensor):
                return audio_chunk.detach().cpu().numpy()
            elif isinstance(audio_chunk, (np.ndarray, list)):
                return np.array(audio_chunk)
            else:
                logger.warning(f"Unexpected audio chunk type: {type(audio_chunk)}")
                return None
        except Exception as e:
            logger.error(f"Error processing audio chunk: {str(e)}")
            return None

    def _verify_model(self):
        """Verify that the TTS model is working correctly."""
        try:
            # Create a temporary test file
            test_text = "Testing Kokoro TTS model initialization."
            test_file = "test_verification.wav"
            
            logger.info("Starting model verification...")
            logger.info(f"Generating test audio for text: {test_text}")
            
            # Generate test audio
            generator = self.pipeline(test_text, voice='af_heart')
            audio_chunks = []
            
            # Collect all audio chunks
            for i, (gs, ps, audio_chunk) in enumerate(generator):
                logger.debug(f"Processing chunk {i}: gs={gs}, ps={ps}")
                processed_chunk = self._process_audio_chunk(audio_chunk)
                if processed_chunk is not None:
                    audio_chunks.append(processed_chunk)
                    logger.debug(f"Added audio chunk of shape {processed_chunk.shape}")
            
            if audio_chunks:
                logger.info(f"Collected {len(audio_chunks)} audio chunks")
                # Concatenate chunks and save
                full_audio = np.concatenate(audio_chunks)
                logger.info(f"Concatenated audio shape: {full_audio.shape}")
                
                sf.write(test_file, full_audio, 24000)
                logger.info(f"Saved test audio to {test_file}")
                
                if os.path.exists(test_file):
                    file_size = os.path.getsize(test_file)
                    logger.info(f"Test file created successfully, size: {file_size} bytes")
                    os.remove(test_file)  # Clean up test file
                else:
                    logger.error("Test file was not created")
                    self.pipeline = None
            else:
                logger.error("No audio chunks were generated")
                self.pipeline = None
                    
        except Exception as e:
            logger.error(f"TTS model verification failed: {str(e)}")
            self.pipeline = None
    
    def is_available(self):
        """Check if TTS is available and working."""
        return self.pipeline is not None
    
    def generate_speech(self, text, output_path, voice='af_heart'):
        """Generate speech from text and save to file."""
        if not self.is_available():
            raise Exception("TTS model is not available")
        
        # Validate input
        if not text or not text.strip():
            raise Exception("Text cannot be empty")
        
        if len(text.strip()) > 1000:
            raise Exception("Text is too long (max 1000 characters)")
        
        try:
            logger.info(f"Generating speech for text: {text[:50]}...")
            logger.info(f"Using voice: {voice}")
            
            # Map frontend voice codes to proper Kokoro voice codes and language codes
            voice_mapping = {
                'af_heart': ('af_heart', 'a'),  # American English - Default
                'en_GB': ('bf_alice', 'b'),     # British English - British Female Alice
            }
            
            # Get mapped voice code and language code
            if voice in voice_mapping:
                mapped_voice, lang_code = voice_mapping[voice]
                logger.info(f"Mapped voice '{voice}' to '{mapped_voice}' with language code '{lang_code}'")
            else:
                mapped_voice = voice
                lang_code = 'a'  # Default to American English
                logger.info(f"Using unmapped voice '{voice}' with default language code '{lang_code}'")
            
            # Generate audio using the pipeline with multiple fallback strategies
            generator = None
            
            # Strategy 1: Try with voice parameter and correct language code
            try:
                logger.info(f"Trying with voice parameter '{mapped_voice}' and language code '{lang_code}'...")
                
                # Use the appropriate pipeline for the language code
                if lang_code in self.pipelines:
                    pipeline = self.pipelines[lang_code]
                    logger.info(f"Using pipeline for language code '{lang_code}'")
                else:
                    pipeline = self.pipeline  # Fallback to default
                    logger.info(f"Using default pipeline (language code '{lang_code}' not available)")
                
                generator = pipeline(text, voice=mapped_voice)
                logger.info("Successfully created generator with voice parameter")
            except Exception as voice_error:
                logger.warning(f"Voice parameter failed: {str(voice_error)}")
                
                # Strategy 2: Try without voice parameter
                try:
                    logger.info("Trying without voice parameter...")
                    generator = pipeline(text)
                    logger.info("Successfully created generator without voice parameter")
                except Exception as no_voice_error:
                    logger.error(f"No voice parameter also failed: {str(no_voice_error)}")
                    
                    # Strategy 3: Try with different text format
                    try:
                        logger.info("Trying with simplified text...")
                        simplified_text = text.strip()[:100]  # Limit text length
                        generator = pipeline(simplified_text)
                        logger.info("Successfully created generator with simplified text")
                    except Exception as simplified_error:
                        logger.error(f"All strategies failed: {str(simplified_error)}")
                        raise Exception(f"All TTS generation strategies failed. Last error: {str(simplified_error)}")
            
            if generator is None:
                raise Exception("Failed to create TTS generator")
            
            audio_chunks = []
            
            # Collect all audio chunks with timeout protection
            max_chunks = 100  # Prevent infinite loops
            chunk_count = 0
            
            try:
                for i, (gs, ps, audio_chunk) in enumerate(generator):
                    chunk_count += 1
                    if chunk_count > max_chunks:
                        logger.warning(f"Reached maximum chunk limit ({max_chunks}), stopping")
                        break
                        
                    logger.debug(f"Processing chunk {i}: gs={gs}, ps={ps}")
                    processed_chunk = self._process_audio_chunk(audio_chunk)
                    if processed_chunk is not None:
                        audio_chunks.append(processed_chunk)
                        logger.debug(f"Added audio chunk of shape {processed_chunk.shape}")
            except Exception as chunk_error:
                logger.error(f"Error processing audio chunks: {str(chunk_error)}")
                if not audio_chunks:
                    raise Exception(f"Failed to process audio chunks: {str(chunk_error)}")
            
            if not audio_chunks:
                raise Exception("TTS generation produced no audio chunks")
            
            logger.info(f"Collected {len(audio_chunks)} audio chunks")
            
            # Concatenate chunks and save
            try:
                full_audio = np.concatenate(audio_chunks)
                logger.info(f"Concatenated audio shape: {full_audio.shape}")
                
                # Ensure output directory exists
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                # Save as WAV first
                sf.write(output_path, full_audio, 24000)
                logger.info(f"Successfully generated speech and saved to: {output_path}")
                
                # Convert to MP3 if the output path is MP3
                if output_path.endswith('.mp3'):
                    try:
                        import subprocess
                        wav_path = output_path.replace('.mp3', '.wav')
                        os.rename(output_path, wav_path)
                        
                        # Use ffmpeg to convert WAV to MP3
                        result = subprocess.run([
                            'ffmpeg', '-i', wav_path, '-acodec', 'mp3', 
                            '-ab', '128k', output_path, '-y'
                        ], check=True, capture_output=True, text=True)
                        
                        # Remove temporary WAV file
                        os.remove(wav_path)
                        logger.info(f"Successfully converted to MP3: {output_path}")
                    except subprocess.CalledProcessError as mp3_error:
                        logger.warning(f"MP3 conversion failed: {str(mp3_error)}")
                        logger.warning(f"FFmpeg stderr: {mp3_error.stderr}")
                        # Keep the WAV file if MP3 conversion fails
                        if os.path.exists(wav_path):
                            os.rename(wav_path, output_path.replace('.mp3', '.wav'))
                        logger.info(f"Falling back to WAV format: {output_path.replace('.mp3', '.wav')}")
                    except FileNotFoundError:
                        logger.warning("FFmpeg not found, falling back to WAV format")
                        # Keep the WAV file if FFmpeg is not available
                        if os.path.exists(wav_path):
                            os.rename(wav_path, output_path.replace('.mp3', '.wav'))
                        logger.info(f"Falling back to WAV format: {output_path.replace('.mp3', '.wav')}")
                    except Exception as mp3_error:
                        logger.warning(f"Unexpected MP3 conversion error: {str(mp3_error)}")
                        # Keep the WAV file if MP3 conversion fails
                        if os.path.exists(wav_path):
                            os.rename(wav_path, output_path.replace('.mp3', '.wav'))
                        logger.info(f"Falling back to WAV format: {output_path.replace('.mp3', '.wav')}")
                
                return True
                
            except Exception as save_error:
                logger.error(f"Failed to save audio file: {str(save_error)}")
                raise Exception(f"Failed to save audio file: {str(save_error)}")
            
        except Exception as e:
            logger.error(f"Failed to generate speech: {str(e)}")
            logger.error(f"Error type: {type(e).__name__}")
            logger.error(f"Text that failed: {text[:100]}...")
            logger.error(f"Voice that failed: {voice}")
            raise Exception(f"TTS generation failed: {str(e)}") 