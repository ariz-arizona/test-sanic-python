.PHONY: test test-down test-build up up-down

COMPOSE_FILE = compose.test.yaml
COMPOSE_MAIN = compose.yaml

# Копирование конфигурационных файлов
env-init:
	@echo "⚙️ Initializing environment files..."
	cp -n .env.example .env
	cp -n app/.env.example app/.env
	@echo "✅ Environment files initialized."
	
# Запуск основного приложения
up:
	docker-compose -f $(COMPOSE_MAIN) up --build --detach

# Остановка основного приложения
up-down:
	docker-compose -f $(COMPOSE_MAIN) down

# Сборка тестовых образов
test-build:
	docker-compose -f $(COMPOSE_FILE) build

# Запуск тестов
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

# Остановка тестовых контейнеров
test-down:
	docker-compose -f $(COMPOSE_FILE) down -v

test-full: test-build test
	@echo "$(GREEN)🎉 Full test cycle completed successfully!$(NC)"