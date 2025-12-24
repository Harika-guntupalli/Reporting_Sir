"""
AI Report Agent - Main Entry Point
Similar to SAP Crystal Reports but powered by AI
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from Configuration.settings import settings

# Import routes
from src.api.routes import router as api_router

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered report generation system similar to SAP Crystal Reports",
    version="0.2.0",
    debug=settings.DEBUG
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router)

# Mount static files for generated reports
app.mount("/reports", StaticFiles(directory=str(settings.REPORT_OUTPUT_DIR)), name="reports")


@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "AI Report Agent API",
        "version": "0.2.0",
        "status": "running",
        "docs": "/docs",
        "api": "/api/v1"
    }


@app.on_event("startup")
async def startup_event():
    """Startup event handler"""
    print(f"Starting {settings.APP_NAME}...")
    print(f"Environment: {settings.APP_ENV}")
    print(f"Debug Mode: {settings.DEBUG}")
    print(f"API Documentation: http://{settings.API_HOST}:{settings.API_PORT}/docs")

    # Create necessary directories
    settings.REPORT_OUTPUT_DIR.mkdir(exist_ok=True)
    settings.TEMP_FILES_DIR.mkdir(exist_ok=True)


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event handler"""
    print(f"Shutting down {settings.APP_NAME}...")


if __name__ == "__main__":
    print(f"Starting {settings.APP_NAME}...")
    print(f"Environment: {settings.APP_ENV}")
    print(f"Debug Mode: {settings.DEBUG}")
    print(f"Server: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"API Docs: http://{settings.API_HOST}:{settings.API_PORT}/docs")

    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )