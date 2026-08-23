.PHONY: build build-dev help list up shell down attach

DOCKER_COMPOSE_EXEC=$$(command -v docker-compose >/dev/null 2>&1 && echo 'docker-compose' || echo 'docker compose')

DEFAULT_DOCKER_COMPOSE_ARGS=-f docker-compose.yml
PROD_DOCKER_COMPOSE_ARGS=${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.prod.yml
DEV_DOCKER_COMPOSE_ARGS=${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.dev.yml

help: ## This help
	@grep -F "##" $(MAKEFILE_LIST) | grep -vF '@grep -F "##" $$(MAKEFILE_LIST)' | sed -E 's/(:).*##/\1/' | sort

list: ## List all targets
	@make -qp | awk -F':' '/^[a-zA-Z0-9][^$$#\/\t=]*:([^=]|$$)/ {split($$1,A,/ /);for(i in A)print A[i]}'

build-prod: ## Build API container with production requirements
	${DOCKER_COMPOSE_EXEC} ${PROD_DOCKER_COMPOSE_ARGS} build --parallel

build-dev: ## Build API container with dev/test requirements
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} build --parallel

up-dev: ## Run vittlify on port 8000
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} up -d

up-prod:
	${DOCKER_COMPOSE_EXEC} ${PROD_DOCKER_COMPOSE_ARGS} up -d

shell: up-dev ## Open a shell into a running vittlify container
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} exec vittlify /bin/bash

db-up:
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} up -d postgres

db-shell: db-up
	${DOCKER_COMPOSE_EXEC} exec postgres /bin/bash

dropdb: down db-up ## Drop postgres db
	${DOCKER_COMPOSE_EXEC} exec postgres dropdb -U postgres postgres || true

createdb: down db-up ## Create postgres db
	${DOCKER_COMPOSE_EXEC} exec postgres createdb -U postgres postgres

down:
	${DOCKER_COMPOSE_EXEC} down

fresh: ## Reload a fresh copy of the application
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} down -v
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} up -d
	sleep 3
	${DOCKER_COMPOSE_EXEC} exec vittlify /bin/bash -c 'python manage.py migrate'

attach:
	docker attach $$(docker ps -qf name=vittlify_vittlify_1)

tests: build-dev ## Run tests
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} run vittlify /bin/bash -c 'python manage.py test'

check-migrations: build-dev ## Check for missing migrations
	${DOCKER_COMPOSE_EXEC} ${DEV_DOCKER_COMPOSE_ARGS} run vittlify /bin/bash -c 'python manage.py makemigrations --check'

publish: build-prod ## Publish container image to dockerhub
	docker push kyokley/vittlify
	docker push kyokley/vittlify-node

SOCKET ?= /tmp/vittlify-pgdump-socket
# May need to set this to host.docker.internal on mac os systems
DOCKER_LOCALHOST ?= localhost

db-reload: dropdb createdb ## Dump db for loading locally
	echo SOCKET=${SOCKET}
	echo ALMAGEST_SSH_SERVER=${ALMAGEST_SSH_SERVER}
	echo DOCKER_LOCALHOST=${DOCKER_LOCALHOST}
	ssh -q -M -S ${SOCKET} -fnNT -L 5632:localhost:5632 ${ALMAGEST_SSH_SERVER} 2>&1 >/dev/null
	docker run \
        --rm -it \
        --net=host \
        -e "PGTZ=America/Chicago" \
        -v "$$HOME/.pgpass:/root/.pgpass" \
        --entrypoint "pg_dump" \
        kyokley/psql \
        -U postgres -h ${DOCKER_LOCALHOST} -p 5632 -d postgres | docker run \
        --rm -i \
        --net=host \
        -v "$$HOME/.pgpass:/root/.pgpass" \
        kyokley/psql \
        -U postgres -h ${DOCKER_LOCALHOST} -p 5633 postgres
	ssh -q -S ${SOCKET} -O exit ${ALMAGEST_SSH_SERVER} 2>&1 >/dev/null
