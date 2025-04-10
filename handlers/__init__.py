from handlers.auth import router as router_auth
from handlers.user import router as router_user
from handlers.recognition import router as router_recongnition

routers = [router_auth, router_user, router_recongnition]