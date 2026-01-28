# CV Maker Agent - Render Deployment Guide

## Prerequisites
- GitHub repository with the cv_maker_agent code
- Render account
- API Keys: Gemini API Key (recommended), or OpenAI/DeepSeek
- Supabase project (optional, for file storage)

## Deployment Steps

### 1. Push to GitHub
Ensure your latest code is pushed to your GitHub repository:
```bash
git add .
git commit -m "Prepare cv_maker_agent for Render deployment"
git push origin main
```

### 2. Create New Web Service on Render

1. Go to [Render Dashboard](https://dashboard.render.com/)
2. Click **"New +"** → **"Blueprint"**
3. Connect your GitHub repository
4. Render will automatically detect `render.yaml` and provision:
   - **Web Service**: `cv-maker-agent` (Docker container with LaTeX support)
   - **Redis Instance**: `cv-maker-redis` (Managed Redis for session storage)

### 3. Configure Environment Variables

In the Render dashboard, navigate to your `cv-maker-agent` service and set the following environment variables:

#### Required Variables
- `GEMINI_API_KEY`: Your Google Gemini API key
- `LLM_PROVIDER`: Set to `gemini`

#### Optional (if using other providers)
- `OPENAI_API_KEY`: Your OpenAI API key (if using GPT-4o)
- `DEEPSEEK_API_KEY`: Your DeepSeek API key

#### Database & Storage (if needed)
- `DATABASE_URL`: PostgreSQL connection string (if using persistent storage)
- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_KEY`: Your Supabase anon/service key

#### Integration
- `BACKEND_API_URL`: URL of your main backend service (e.g., `https://your-backend.onrender.com/api/v1`)

**Note:** `REDIS_URL` is automatically injected by Render from the managed Redis service.

### 4. Deploy

1. Click **"Manual Deploy"** → **"Deploy latest commit"**
2. Monitor the build logs for any errors
3. Wait for the deployment to complete (~5-10 minutes due to LaTeX installation)

### 5. Verify Deployment

Once deployed, test the health endpoint:
```bash
curl https://cv-maker-agent.onrender.com/health
```

Expected response:
```json
{
  "status": "active",
  "service": "cv_maker_agent"
}
```

### 6. Test the API

Create a test portfolio session:
```bash
curl -X POST https://cv-maker-agent.onrender.com/api/v1/session/start \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user",
    "profile_context": {"full_name": "Test User"},
    "session_type": "portfolio"
  }'
```

## Architecture Notes

- **LaTeX Support**: The Docker image includes full TeXLive distribution for PDF generation
- **Redis**: Managed by Render, automatically connected via `REDIS_URL`
- **Cold Starts**: May take ~30s for first request after inactivity (free tier)
- **Resource Usage**: Starter plan recommended (Docker + LaTeX requires ~512MB RAM)

## Troubleshooting

### Build Failures
- **Issue**: LaTeX installation timeout
- **Solution**: Render's build process handles this automatically; wait for retry

### Health Check Fails
- **Issue**: Service not responding
- **Solution**: Check logs for missing environment variables or port binding issues

### LLM Errors
- **Issue**: "Invalid API Key" or "Rate Limit"
- **Solution**: Verify `GEMINI_API_KEY` is set correctly and has quota

## Cost Estimate (Render Starter Plan)
- **Web Service**: ~$7/month
- **Redis**: ~$7/month
- **Total**: ~$14/month for production-ready deployment

---

**Next Steps**: After deployment, update your mobile app's API configuration to point to the new Render URL.
