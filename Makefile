.PHONY: test test-down test-build

COMPOSE_FILE = compose.test.yaml

test-build:
	docker-compose -f $(COMPOSE_FILE) build

test:
	@echo "🚀 Running tests..."
	@docker-compose -f $(COMPOSE_FILE) up --abort-on-container-exit --exit-code-from back-test; \
	EXIT_CODE=$$?; \
	docker-compose -f $(COMPOSE_FILE) down -v; \
	if [ $$EXIT_CODE -eq 0 ]; then \
		echo "✅ Tests passed!"; \
	else \
		echo "❌ Tests failed with exit code: $$EXIT_CODE"; \
	fi; \
	exit $$EXIT_CODE

test-down:
	docker-compose -f $(COMPOSE_FILE) down -v