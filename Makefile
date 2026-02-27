.PHONY: build
build:
	cd backend && uv lock && uv export --frozen --all-groups --format requirements.txt --no-hashes --output-file requirements.txt
	docker compose build
	docker compose up -d

.PHONY: sync
sync:
	docker compose exec backend python manage.py sync_from_lcr

.PHONY: sync_profile
sync_profile:
	docker compose exec backend python manage.py sync_profile_from_lcr
