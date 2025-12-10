# Polza Email Validation Pipeline - Makefile
# Автоматизация управления проектом

.PHONY: help install test clean run-sample run-full demo setup-dev

# Переменные
PYTHON := python3
VENV_DIR := .venv
SRC_DIR := src
DATA_DIR := data
REPORTS_DIR := reports
CONFIG_DIR := config

# Цвета для вывода
YELLOW := \033[1;33m
GREEN := \033[1;32m
RED := \033[1;31m
BLUE := \033[1;34m
NC := \033[0m # No Color

help: ## Показать справку
	@echo "$(BLUE)Polza Email Validation Pipeline v2.0$(NC)"
	@echo "====================================="
	@echo ""
	@echo "$(YELLOW)Доступные команды:$(NC)"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  $(GREEN)%-15s$(NC) %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Установить зависимости
	@echo "$(YELLOW)Установка зависимостей...$(NC)"
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt
	@echo "$(GREEN)✅ Зависимости установлены$(NC)"

setup-dev: install ## Настроить окружение разработки
	@echo "$(YELLOW)Настройка окружения разработки...$(NC)"
	$(PYTHON) -m pip install -e .
	@if [ ! -f $(CONFIG_DIR)/.env ]; then \
		cp $(CONFIG_DIR)/.env.example $(CONFIG_DIR)/.env; \
		echo "$(YELLOW)⚠️  Настройте файл $(CONFIG_DIR)/.env$(NC)"; \
	fi
	@echo "$(GREEN)✅ Окружение разработки готово$(NC)"

generate-data: ## Сгенерировать тестовые данные (1200 email)
	@echo "$(YELLOW)Генерация тестовых данных...$(NC)"
	@mkdir -p $(DATA_DIR)
	$(PYTHON) generate_emails.py
	@echo "$(GREEN)✅ Данные сгенерированы$(NC)"

validate-sample: ## Проверить выборку email (50 адресов)
	@echo "$(YELLOW)Валидация выборки email...$(NC)"
	@mkdir -p $(REPORTS_DIR)
	PYTHONPATH=. $(PYTHON) -m $(SRC_DIR).email_validator --file $(DATA_DIR)/test_emails_sample.txt --output $(REPORTS_DIR)/sample_validation.txt
	@echo "$(GREEN)✅ Выборка проверена$(NC)"

validate-full: ## Проверить все 1200 email адресов  
	@echo "$(YELLOW)Полная валидация 1200 email...$(NC)"
	@echo "$(RED)⚠️  Это может занять 5-10 минут$(NC)"
	@mkdir -p $(REPORTS_DIR)
	PYTHONPATH=. $(PYTHON) -m $(SRC_DIR).email_validator --file $(DATA_DIR)/test_emails_1200.txt --output $(REPORTS_DIR)/full_validation.txt --format json
	@echo "$(GREEN)✅ Полная валидация завершена$(NC)"

send-telegram: ## Отправить тестовое сообщение в Telegram
	@echo "$(YELLOW)Тест отправки в Telegram...$(NC)"
	@echo "Проверка Telegram бота - $(shell date)" > /tmp/test_message.txt
	@echo "Статус: ✅ Работает" >> /tmp/test_message.txt  
	@echo "#polza #test" >> /tmp/test_message.txt
	PYTHONPATH=. $(PYTHON) -m $(SRC_DIR).telegram_bot /tmp/test_message.txt
	@rm -f /tmp/test_message.txt
	@echo "$(GREEN)✅ Сообщение отправлено$(NC)"

run-pipeline: ## Запустить полный pipeline (выборка + Telegram)
	@echo "$(YELLOW)Запуск pipeline...$(NC)"
	@mkdir -p $(REPORTS_DIR) 
	PYTHONPATH=. $(PYTHON) email_pipeline.py $(DATA_DIR)/test_emails_sample.txt
	@echo "$(GREEN)✅ Pipeline завершен$(NC)"

run-full-pipeline: ## Запустить pipeline для всех 1200 адресов
	@echo "$(YELLOW)Запуск полного pipeline (1200 email)...$(NC)"
	@echo "$(RED)⚠️  Это займет 10-15 минут и отправит большой отчет в Telegram$(NC)"
	@read -p "Продолжить? (y/N) " confirm && [ "$$confirm" = "y" ]
	@mkdir -p $(REPORTS_DIR)
	PYTHONPATH=. $(PYTHON) email_pipeline.py $(DATA_DIR)/test_emails_1200.txt
	@echo "$(GREEN)✅ Полный pipeline завершен$(NC)"

demo: generate-data validate-sample send-telegram ## Полная демонстрация функций
	@echo "$(BLUE)🎉 Демонстрация завершена!$(NC)"
	@echo "$(GREEN)Проверьте отчеты в папке $(REPORTS_DIR)/$(NC)"

test: ## Запустить тесты (если есть)
	@echo "$(YELLOW)Запуск тестов...$(NC)"
	@if [ -d "tests" ] && [ -f "tests/test_*.py" ]; then \
		$(PYTHON) -m pytest tests/ -v; \
	else \
		echo "$(YELLOW)ℹ️  Тесты не найдены$(NC)"; \
	fi

clean: ## Очистить временные файлы
	@echo "$(YELLOW)Очистка временных файлов...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.log" -delete 2>/dev/null || true
	rm -rf build/ dist/ *.egg-info/ .pytest_cache/
	@echo "$(GREEN)✅ Очистка завершена$(NC)"

structure: ## Показать структуру проекта
	@echo "$(BLUE)Структура проекта:$(NC)"
	@tree -I '__pycache__|*.pyc|.venv|.git' --charset ascii . || find . -type f -name "*.py" -o -name "*.txt" -o -name "*.md" | grep -v __pycache__ | sort

status: ## Показать статус проекта
	@echo "$(BLUE)Статус проекта:$(NC)"
	@echo "📁 Структура:"
	@ls -la | grep -E "^d" | awk '{print "  " $$9 "/"}'
	@echo "📧 Данные:"
	@if [ -f "$(DATA_DIR)/test_emails_1200.txt" ]; then \
		echo "  ✅ 1200 email сгенерированы"; \
	else \
		echo "  ❌ Данные не сгенерированы (make generate-data)"; \
	fi
	@echo "⚙️  Конфигурация:"
	@if [ -f "$(CONFIG_DIR)/.env" ]; then \
		echo "  ✅ .env настроен"; \
	else \
		echo "  ❌ .env не настроен (cp config/.env.example config/.env)"; \
	fi
	@echo "📊 Отчеты:"
	@if [ -d "$(REPORTS_DIR)" ] && [ "$$(ls -A $(REPORTS_DIR) 2>/dev/null)" ]; then \
		echo "  📁 $$(ls $(REPORTS_DIR) | wc -l) отчетов в $(REPORTS_DIR)/"; \
	else \
		echo "  📂 Отчеты отсутствуют"; \
	fi

# Цель по умолчанию
.DEFAULT_GOAL := help