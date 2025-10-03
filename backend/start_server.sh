#!/bin/bash
# Animal Rescue Network - Server Startup Script

echo "🐾 Starting Animal Rescue Network API..."

# Navigate to the backend directory
cd "$(dirname "$0")"

# Check if virtual environment is activated
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo "✅ Virtual environment is active: $VIRTUAL_ENV"
else
    echo "⚠️  Virtual environment not detected. Please activate your .venv"
fi

# Check if required packages are installed
python -c "import fastapi, uvicorn" 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✅ FastAPI and uvicorn are installed"
else
    echo "❌ FastAPI or uvicorn not found. Installing..."
    pip install fastapi uvicorn python-multipart python-dotenv
fi

# Try different ports to avoid conflicts
ports=(8000 8001 5001 3000 9000)

for port in "${ports[@]}"; do
    echo "🔍 Trying port $port..."

    # Check if port is available
    if ! lsof -i:$port > /dev/null 2>&1; then
        echo "✅ Port $port is available"
        echo "🚀 Starting server on http://127.0.0.1:$port"
        echo "📚 API Documentation: http://127.0.0.1:$port/docs"
        echo "❤️  Health Check: http://127.0.0.1:$port/health"
        echo ""

        # Start the server
        uvicorn app_simple:app --host 0.0.0.0 --port $port --reload
        exit 0
    else
        echo "⚠️  Port $port is in use, trying next..."
    fi
done

echo "❌ All ports are in use. Please free up a port or restart your terminal."
