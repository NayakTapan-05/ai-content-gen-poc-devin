.PHONY: help setup up down dev clean test

help:
	@echo "Brand DNAi Content Studio - Development Commands"
	@echo ""
	@echo "  make setup    - Initial setup (create directories, install dependencies)"
	@echo "  make up       - Start all services with docker-compose"
	@echo "  make down     - Stop all services"
	@echo "  make dev      - Start services in development mode"
	@echo "  make clean    - Clean generated files and caches"
	@echo "  make test     - Run smoke tests"
	@echo ""

setup:
	@echo "Creating directory structure..."
	mkdir -p data/chroma data/uploaded_files data/outputs/images data/outputs/videos
	mkdir -p models/text models/image models/video
	@echo "Installing backend dependencies..."
	cd backend && poetry install
	@echo "Installing frontend dependencies..."
	cd frontend && npm install
	@echo "Setup complete!"

up:
	docker-compose up -d
	@echo "Services started. Backend: http://localhost:8000, Frontend: http://localhost:3000"

down:
	docker-compose down

dev:
	@echo "Starting backend..."
	cd backend && poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
	@echo "Starting frontend..."
	cd frontend && npm run dev &
	@echo "Services started. Backend: http://localhost:8000, Frontend: http://localhost:3000"

clean:
	@echo "Cleaning caches and generated files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	cd frontend && rm -rf .next node_modules 2>/dev/null || true
	@echo "Clean complete!"

test:
	@echo "Running smoke tests..."
	cd backend && poetry run pytest tests/ -v
	@echo "Tests complete!"
