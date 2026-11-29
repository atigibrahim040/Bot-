import os

API_ID = int(os.getenv("API_ID", "34234895"))
API_HASH = os.getenv("API_HASH", "cf8e9a94f048529e521e854fda3cb096")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "6963965798"))
SESSION_SECRET = os.getenv("SESSION_SECRET", "Lhosayn2079").encode()
GITHUB_TOKEN = os.getenv("GH_PAT", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "atigibrahim040/Bot-")
MINIAPP_URL = os.getenv("MINIAPP_URL", "https://atigibrahim040.github.io/Bot-/miniapp/")
DATA_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
