from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from api.core.database import Base, engine
from fastapi.staticfiles import StaticFiles
from pathlib import Path
 
from api.routes import payments
from api.models import member, account
from api.models import transaction
from api.routes import transaction as transaction_route
from api.routes import member as member_route, account as account_route, report as report_router
from api.routes import demand as demand_route
from api.routes import receipts
from api.routes import loan as loan_route
from api.routes import collection
from api.routes import member_import_router
from api.routes import login as login_route
from api.routes import rd
from api.routes import fd

app = FastAPI()   

base_dir = Path(__file__).resolve().parent.parent
static_directory = base_dir / "static_inventory"
app.mount("/static_inventory", StaticFiles(directory=static_directory), name="static")

# ✅ NOW this will work
#Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],    
)

API_PREFIX = "/credit_society/api/v1"

app.include_router(member_route.router, prefix=f"{API_PREFIX}/members", tags=["Members"])
app.include_router(member_import_router.router, prefix=f"{API_PREFIX}/member-import", tags=["Member Import"])
app.include_router(account_route.router, prefix=f"{API_PREFIX}/accounts", tags=["Accounts"])
app.include_router(transaction_route.router, prefix=f"{API_PREFIX}/transactions", tags=["Transactions"])
app.include_router(receipts.router, prefix=f"{API_PREFIX}/receipts", tags=["Receipts"])
app.include_router(payments.router, prefix=f"{API_PREFIX}/payments", tags=["Payments"])
app.include_router(demand_route.router, prefix=f"{API_PREFIX}/demands", tags=["Demands"])
app.include_router(collection.router, prefix=f"{API_PREFIX}/collections", tags=["Collections"])
app.include_router(report_router.router, prefix=f"{API_PREFIX}/reports", tags=["Reports"])
app.include_router(loan_route.router, prefix=f"{API_PREFIX}/loans", tags=["Loans"])
app.include_router(login_route.router, prefix=f"{API_PREFIX}/auth", tags=["Authentication"])
app.include_router(rd.router, prefix=f"{API_PREFIX}/rd", tags=["RD"])
app.include_router(fd.router, prefix=f"{API_PREFIX}/fd", tags=["FD"])