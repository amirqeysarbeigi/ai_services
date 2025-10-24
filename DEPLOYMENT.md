# Server Deployment Guide

## TTS Model Setup

Your AI Services application uses the Kokoro TTS model which needs to be downloaded and cached on the server before the application can use it.

### Quick Setup

1. **Run the model download script:**
   ```bash
   python download_models.py
   ```

2. **Verify the model was downloaded:**
   ```bash
   ls -la ~/.cache/huggingface/hub/models--hexgrad--Kokoro-82M/
   ```

### Manual Setup (if automatic download fails)

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up Hugging Face cache directory:**
   ```bash
   mkdir -p ~/.cache/huggingface/hub
   ```

3. **Download the model manually:**
   ```python
   from kokoro import KPipeline
   pipeline = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
   # This will download the model automatically
   ```

### Server Requirements

- **Python 3.8+**
- **Internet connection** for initial model download
- **Disk space:** ~500MB for the TTS model
- **Memory:** 2GB+ RAM recommended

### Environment Variables

Set these environment variables on your server:

```bash
export SECRET_KEY="your-secret-key-here"
export MAIL_USERNAME="your-email@gmail.com"
export MAIL_PASSWORD="your-app-password"
```

### Troubleshooting

#### Model Not Found Error
If you see "TTS model not available" errors:

1. Check if the model directory exists:
   ```bash
   ls -la ~/.cache/huggingface/hub/models--hexgrad--Kokoro-82M/
   ```

2. If it doesn't exist, run:
   ```bash
   python download_models.py
   ```

3. Check permissions:
   ```bash
   chmod -R 755 ~/.cache/huggingface/
   ```

#### Permission Errors
If you get permission errors:

```bash
sudo chown -R $USER:$USER ~/.cache/huggingface/
chmod -R 755 ~/.cache/huggingface/
```

#### Internet Connection Issues
If the server can't download the model:

1. Download the model on a machine with internet access
2. Copy the model directory to the server:
   ```bash
   scp -r ~/.cache/huggingface/hub/models--hexgrad--Kokoro-82M/ user@server:~/.cache/huggingface/hub/
   ```

### Production Deployment

For production servers, consider:

1. **Pre-download models** during deployment
2. **Set up monitoring** for model availability
3. **Use a reverse proxy** (nginx) for better performance
4. **Set up log rotation** for application logs

### Docker Deployment (Optional)

If using Docker, add this to your Dockerfile:

```dockerfile
# Download models during build
RUN python download_models.py
```

Or run the download script in your container startup script.
