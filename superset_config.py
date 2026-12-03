"""Local-development Superset configuration for APINews. Do not expose this setup to the internet."""
import os

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

# Local demo only: MCP is bound to a localhost-only host port in docker-compose.yml.
# The MCP service shares news_superset_home so existing local Superset metadata remains available.
# For remote/production use, enable JWT/OIDC authentication and configure RBAC permissions.
MCP_AUTH_ENABLED = False
MCP_DEV_USERNAME = os.getenv("MCP_DEV_USERNAME", "admin")
MCP_SERVICE_HOST = "0.0.0.0"
MCP_SERVICE_PORT = 5008
# Bật nhúng dashboard bằng Guest Token
import os

FEATURE_FLAGS = {
    **globals().get("FEATURE_FLAGS", {}),
    "EMBEDDED_SUPERSET": True,
}

GUEST_TOKEN_JWT_SECRET = os.environ["GUEST_TOKEN_JWT_SECRET"]
GUEST_ROLE_NAME = "EmbedGuest"
GUEST_TOKEN_JWT_EXP_SECONDS = 300  # Token hết hạn sau 5 phút
from copy import deepcopy
from superset.config import TALISMAN_CONFIG as DEFAULT_TALISMAN_CONFIG

TALISMAN_ENABLED = True

TALISMAN_CONFIG = deepcopy(DEFAULT_TALISMAN_CONFIG)

TALISMAN_CONFIG["content_security_policy"]["frame-ancestors"] = [
    "'self'",
    "http://localhost:8090",
]

TALISMAN_CONFIG["frame_options"] = None