.PHONY: build
build:
	cd backend && poetry lock && poetry export --with dev --without-hashes -f requirements.txt --output requirements.txt
	docker compose build
	docker compose up -d

.PHONY: sync
sync:
	docker compose exec backend python manage.py sync_from_lcr
