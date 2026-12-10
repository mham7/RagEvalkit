# Everything runs in Docker. Pass extra flags with ARGS, e.g. make eval ARGS="--framework langchain"
ARGS ?=
RUN = docker compose run --rm --build cli

.PHONY: ingest eval redteam test up down

ingest:
	$(RUN) ingest $(ARGS)

eval:
	$(RUN) eval $(ARGS)

redteam:
	$(RUN) redteam $(ARGS)

test:
	docker compose run --rm --build test

up:
	docker compose up --build -d app

down:
	docker compose down
