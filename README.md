# TutBerry — Автоматизированная информационная система аренды инструментов

**TutBerry** — это цифровая платформа-маркетплейс для безопасной и прозрачной аренды инструментов и оборудования между частными лицами. Проект предусматривает прозрачную стоимость и защиту от пересекающихся бронирований. Эскроу, рейтинги, чат и модерация относятся к целевой функциональности; полный объём реализации указан в матрице требований.

Проект разработан в рамках дисциплины «Системный анализ».

## Целевые возможности (MVP)
*   **Для Владельца инструмента:** Создание объявлений, управление календарем доступности, подтверждение/отклонение заявок на бронирование, получение оплаты.
*   **Для Арендатора:** Поиск инструментов по фильтрам, просмотр рейтингов и отзывов, оформление заявки, безопасная оплата аренды и залога (эскроу), возврат вещи.

## 🛠 Технологический стек
*   **Backend:** Python 3.11+, Django, PostgreSQL 14+
*   **Frontend:** React 18, TypeScript
*   **Инфраструктура:** Docker, Nginx

## Документация

| Документ | Содержание |
|---|---|
| [Обзор архитектуры](docs/architecture/overview.md) | Назначение системы, структура, архитектурные решения и ограничения |
| [Требования](docs/requirements.md) | Заинтересованные стороны, функциональные и нефункциональные требования, критерии приёмки |
| [Матрица трассировки](docs/traceability.md) | Связь требований с потребностями, решениями и проверками |
| [Модель предметной области](docs/domain/event-storming.md) | События, ограниченные контексты и предметные правила |
| [Журнал архитектурных решений](docs/adr/README.md) | Принятые проектные решения и их обоснования |
| [Архитектурные диаграммы](docs/architecture/README.md) | Контекстная, контейнерная, последовательная и ER-диаграммы |
| [REST API](docs/api/resources.md) | Ресурсы, операции и ответы API |
| [Журнал изменений](docs/CHANGELOG.md) | Изменения проектной документации |

## Запуск учебного стенда с нуля

Требуются Git и Docker Desktop (Docker Compose v2). Для Windows используется PowerShell. Команды запускаются из каталога репозитория.

```powershell
git clone https://github.com/TutBerry/tools.git
cd tools
git switch main
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$rng.Dispose()
$env:JWT_SIGNING_KEY = [System.BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://localhost:8080/health
Invoke-RestMethod http://localhost:8080/ready
```

Дождаться `status: ok` у /ready; если состояние degraded, проверить `docker compose logs api broker cache`. Первый запуск включает загрузку образов, сборку и миграции. Не использовать учебные пароли в production.

Для проверки браузера создать пользователя и демонстрационное объявление:

```powershell
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py shell -c "from uuid import uuid4; from tutberry.models import ListingRecord; ListingRecord.objects.create(owner_id=uuid4(),title='Demo Drill',daily_rate=500,deposit=1000,status='active')"
```

Открыть http://localhost:8081/, войти, выбрать даты, найти Demo Drill, создать заявку, открыть список собственных броней и отменить заявку с причиной. Для просмотра почты учебного стенда — http://localhost:8025/. Остановка без удаления данных: `docker compose down`. При новом запуске использовать тот же ключ JWT для ранее выпущенных токенов; хранить его вне Git.

## Итоговые материалы

- [Системное проектирование](docs/system-design.md)
- [Архитектурный разбор](docs/architecture-review.md)
- [Расчёт нагрузки](docs/load-estimate.md)
- [Ретроспектива](docs/retrospective.md)
- [Пояснительная записка](docs/coursework.md)

Для воспроизведения версии 1.0.0 после публикации метки используется `git checkout v1.0.0` вместо `git switch main`.
