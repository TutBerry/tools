# Ожидания потребителя TutBerry

Клиент React 18 использует существующий контракт OpenAPI 3.0.3. Все успешные ответы проверяются по порождённым схемам.

| Операция | Ожидание клиента | Проверка |
|---|---|---|
| GET /api/listings | items — массив; id, title, category, location, daily_rate, deposit | AJV; пустой список — отдельное состояние |
| POST /api/bookings | 201 с id, status, rent, deposit, total; listing_title для подтверждения | AJV; повтор ключа возвращает 200 и тот же id |
| GET /api/my-bookings | Только собственные брони; listing_title, даты, status, total | AJV; серверный тест изоляции |
| POST /api/bookings/{id}/cancellation | Причина обязательна; 200 с cancelled; 404 для чужой брони; 409 при повторной отмене | Серверный тест и Playwright |
| POST /api/token | access_token, refresh_token, expires_in, token_type | AJV |
| POST /api/token/refresh | Та же форма; 401 удаляет локальную сессию, сеть и 5xx сохраняют её | Тесты клиента и сервера |

Неизвестный статус в списке броней отображается без действий. Не используются created_at, внутренние идентификаторы владельцев, тексты detail для прямого отображения, заголовки RateLimit-* кроме Retry-After.

Изменения контракта: добавлены refresh, отдельный список собственных броней, отмена, listing_title и необязательный Idempotency-Key. Старый POST без ключа сохраняет прежнее поведение; GET /api/bookings остаётся 405. Все изменения аддитивны. Проверка реального браузера добавлена, результаты ещё не подтверждены.
