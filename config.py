import os

# Supabase project used for all storage (database + photos).
# The publishable key is meant to be shipped inside apps; access to data is
# protected by Row Level Security, so only signed-in admins can read or write.
# To use your own Supabase project, set the SUPABASE_URL / SUPABASE_KEY environment
# variables (see README) - otherwise the values below are used.
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://kpcwofblhhbilcecttiw.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_12Zva7vpckCXQp_hFDgbGw_0hfMxMNb")
_PROJECT_REF = SUPABASE_URL.split("//")[-1].split(".")[0]
DASHBOARD_URL = f"https://supabase.com/dashboard/project/{_PROJECT_REF}"

FACES_BUCKET = "faces"
MODELS_BUCKET = "models"
MODEL_PATH = "face_embeddings.npz"

# Shown on the Help Desk and Developer pages - edit these to your own details
APP_VERSION = "3.0"
DEVELOPER_NAME = "Abdullah"
DEVELOPER_ROLE = "Python Developer"
HELP_EMAIL = "support@example.com"      # replace with your support email
HELP_PHONE = "+92 300 0000000"          # replace with your support phone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset(*parts):
    """Absolute path to a bundled file (UI images, Haar cascade)."""
    return os.path.join(BASE_DIR, *parts)
