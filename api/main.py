import os
import sys
import logging
from dotenv import load_dotenv

def setup_proxy_env():
    for var in ["ALL_PROXY", "all_proxy", "HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"]:
        os.environ.pop(var, None)

    proxy_address = "127.0.0.1:7897"

    os.environ["ALL_PROXY"] = f"socks5://{proxy_address}"
    os.environ["all_proxy"] = os.environ["ALL_PROXY"]
    os.environ["HTTP_PROXY"] = f"http://{proxy_address}"
    os.environ["http_proxy"] = os.environ["HTTP_PROXY"]
    os.environ["HTTPS_PROXY"] = f"http://{proxy_address}"
    os.environ["https_proxy"] = os.environ["HTTPS_PROXY"]

    os.environ["NO_PROXY"] = "localhost,127.0.0.1,192.168.2.59,192.168.2.0/24"

    for var in ["ALL_PROXY", "all_proxy", "HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"]:
        value = os.environ.get(var, "")
        if value.startswith("socks://"):
            value = value.replace("socks://", "socks5://")
        value = value.rstrip("/")
        os.environ[var] = value
    print("[INFO] 已设置统一代理环境")
setup_proxy_env()
# Load environment variables from .env file
load_dotenv()

from api.logging_config import setup_logging

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)

# Configure watchfiles logger to show file paths
watchfiles_logger = logging.getLogger("watchfiles.main")
watchfiles_logger.setLevel(logging.DEBUG)  # Enable DEBUG to see file paths

# Add the current directory to the path so we can import the api package
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Apply watchfiles monkey patch BEFORE uvicorn import
is_development = os.environ.get("NODE_ENV") != "production"
if is_development:
    import watchfiles
    current_dir = os.path.dirname(os.path.abspath(__file__))
    logs_dir = os.path.join(current_dir, "logs")
    
    original_watch = watchfiles.watch
    def patched_watch(*args, **kwargs):
        # Only watch the api directory but exclude logs subdirectory
        # Instead of watching the entire api directory, watch specific subdirectories
        api_subdirs = []
        for item in os.listdir(current_dir):
            item_path = os.path.join(current_dir, item)
            if os.path.isdir(item_path) and item != "logs":
                api_subdirs.append(item_path)
        
        # Also add Python files in the api root directory
        api_subdirs.append(current_dir + "/*.py")
        
        return original_watch(*api_subdirs, **kwargs)
    watchfiles.watch = patched_watch

import uvicorn

# Check for required environment variables
required_env_vars = ['GOOGLE_API_KEY', 'OPENAI_API_KEY']
missing_vars = [var for var in required_env_vars if not os.environ.get(var)]
if missing_vars:
    logger.warning(f"Missing environment variables: {', '.join(missing_vars)}")
    logger.warning("Some functionality may not work correctly without these variables.")

# Configure Google Generative AI
import google.generativeai as genai
from api.config import GOOGLE_API_KEY

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
else:
    logger.warning("GOOGLE_API_KEY not configured")

if __name__ == "__main__":
    # Get port from environment variable or use default
    port = int(os.environ.get("PORT", 8001))

    from dotenv import load_dotenv  # === 修改: 导入 dotenv 加载 .env ===
    load_dotenv()  # O(1) 加载 .env 到 os.environ
    # Import the app here to ensure environment variables are set first
    from api.api import app
    from fastapi import Request
    from fastapi.responses import JSONResponse
    import asyncio
    @app.middleware("http")

    async def add_timeout(request: Request, call_next):
        try:
            return await asyncio.wait_for(call_next(request), timeout=3000)  # 新增：5 分钟超时阈值**
        except asyncio.TimeoutError:
            return JSONResponse({"error": "Request timeout"}, status_code=504)
    logger.info(f"Starting Streaming API on port {port}")

    # Run the FastAPI app with uvicorn
    uvicorn.run(
        "api.api:app",
        host="0.0.0.0",
        port=port,
        reload=is_development,
        reload_excludes=["**/logs/*", "**/__pycache__/*", "**/*.pyc"] if is_development else None,
        timeout_keep_alive=3000,
        timeout_graceful_shutdown=6000,
        workers=4 if not is_development else 1
    )
