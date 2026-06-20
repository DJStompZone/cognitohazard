.PHONY: init up down test build logs shell

init:
	python scripts/init_local_env.py

up:
	docker compose up --build

down:
	docker compose down

test:
	docker compose exec backend python manage.py test

build:
	docker compose build

logs:
	docker compose logs -f

shell:
	docker compose exec backend python manage.py shell
