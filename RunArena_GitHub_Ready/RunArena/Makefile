.PHONY: up down logs test build clean

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=150

build:
	docker compose build

test:
	cd backend && python -m pytest -q

clean:
	docker compose down -v
