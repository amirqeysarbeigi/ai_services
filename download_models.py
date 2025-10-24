#!/usr/bin/env python3
"""
Model Download Script for AI Services
Downloads and caches the required TTS model on the server.
"""

import os
import sys
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def download_tts_model():
    """Download and cache the Kokoro TTS model."""
    try:
        logger.info("Starting TTS model download...")
        
        # Import kokoro to trigger model download
        from kokoro import KPipeline
        
        # Check if model is already cached
        model_path = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub", "models--hexgrad--Kokoro-82M")
        
        if os.path.exists(model_path):
            logger.info(f"Model already exists at: {model_path}")
            return True
        
        logger.info("Model not found, downloading...")
        
        # Initialize pipeline to trigger download
        pipeline = KPipeline(
            lang_code='a',  # American English
            repo_id='hexgrad/Kokoro-82M'
        )
        
        # Test the pipeline to ensure it works
        logger.info("Testing model with sample text...")
        test_text = "Hello, this is a test of the TTS model."
        
        # Generate a small test audio
        generator = pipeline(test_text, voice='af_heart')
        audio_chunks = []
        
        for gs, ps, audio_chunk in generator:
            if hasattr(audio_chunk, 'detach'):
                audio_chunks.append(audio_chunk.detach().cpu().numpy())
            else:
                audio_chunks.append(audio_chunk)
            
            # Only process a few chunks for testing
            if len(audio_chunks) >= 3:
                break
        
        if audio_chunks:
            logger.info(f"Successfully downloaded and tested model. Generated {len(audio_chunks)} audio chunks.")
            logger.info(f"Model cached at: {model_path}")
            return True
        else:
            logger.error("Model download failed - no audio generated")
            return False
            
    except Exception as e:
        logger.error(f"Failed to download TTS model: {str(e)}")
        return False

def verify_model_path():
    """Verify the model path and permissions."""
    try:
        # Check if we can access the cache directory
        cache_dir = os.path.join(os.path.expanduser("~"), ".cache")
        huggingface_dir = os.path.join(cache_dir, "huggingface")
        hub_dir = os.path.join(huggingface_dir, "hub")
        
        # Create directories if they don't exist
        os.makedirs(hub_dir, exist_ok=True)
        
        logger.info(f"Cache directory: {cache_dir}")
        logger.info(f"Hugging Face directory: {huggingface_dir}")
        logger.info(f"Hub directory: {hub_dir}")
        
        # Check write permissions
        test_file = os.path.join(hub_dir, "test_write.tmp")
        try:
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            logger.info("Write permissions verified")
            return True
        except Exception as e:
            logger.error(f"Write permission test failed: {str(e)}")
            return False
            
    except Exception as e:
        logger.error(f"Failed to verify model path: {str(e)}")
        return False

def main():
    """Main function to download and verify models."""
    logger.info("=== AI Services Model Download Script ===")
    
    # Verify paths and permissions
    if not verify_model_path():
        logger.error("Path verification failed. Please check permissions.")
        sys.exit(1)
    
    # Download TTS model
    if download_tts_model():
        logger.info("✅ TTS model download completed successfully!")
        logger.info("Your server should now be able to use the TTS functionality.")
    else:
        logger.error("❌ TTS model download failed!")
        logger.error("Please check your internet connection and try again.")
        sys.exit(1)

if __name__ == "__main__":
    main()
