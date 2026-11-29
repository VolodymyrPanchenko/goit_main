# Частина 1 — Streaming Pipeline

MySQL → Kafka → Spark Structured Streaming → Kafka та MySQL.

## Передумови

Docker Desktop у режимі Linux containers і Docker Compose. CSV `athlete_bio.csv` та `athlete_event_results.csv` повинні бути у `data/`. Перший запуск потребує інтернету для образів і Maven залежностей.

CSV не входять до репозиторію. Перед першим запуском завантажте файли з [сервера GoIT](https://ftp.goit.study/neoversity/) та покладіть у `part1/data/` без зміни назв:

- [athlete_bio.csv](https://ftp.goit.study/neoversity/athlete_bio.csv)
- [athlete_event_results.csv](https://ftp.goit.study/neoversity/athlete_event_results.csv)

Усі команди виконуються з папки `part1`.

## Перший запуск з порожніми томами

```powershell
docker compose --profile ingest up
```

MySQL створює `olympic_dataset` та імпортує CSV через `init/01-import.sh`. `kafka-init` створює обидва топіки з `--if-not-exists`. Spark та producer чекають успішної ініціалізації. Producer надсилає JSON події у `athlete_event_results`, Spark очищає біографії, виконує join та накопичувальні агрегати, записує їх у `athlete_avg_stats` у Kafka та MySQL.

Ознаки виконання: `PUBLISHED: 316834 rows`, `SAVED BATCH ...`. Потік залишається RUNNING після обробки даних, очікуючи нові події. Кількість батчів залежить від швидкості надходження подій.

## Повторний запуск

```powershell
docker compose up
```

Профіль `ingest` повторно не вмикайте: перезапуск producer повторно надсилає всі події. Якщо producer вже працює, звичайний up його не перезапускає. Spark використовує checkpoint і продовжує читання з попередніх offsets.

Зупинка у терміналі: `Ctrl+C`. Також `docker compose --profile ingest stop` зупиняє сервіси, зберігаючи томи. Для звичайної зупинки не використовуйте `down -v`: це видаляє дані.

## Інтерфейси

- Kafka UI: http://localhost:18080 — Topics → athlete_avg_stats → Messages.
- Spark UI: http://localhost:4040 — Structured Streaming, SQL та Jobs.
- Producer Spark UI: http://localhost:4041 — доступний під час роботи producer.
- DBeaver: host 127.0.0.1, port 3307, database olympic_dataset, user root, password localrootpass. Driver properties: allowPublicKeyRetrieval=true, useSSL=false.

## Перегляд результатів

```powershell
docker compose exec spark /opt/spark/bin/spark-submit /opt/spark/work-dir/src/read_results.py
```

Скрипт друкує ACTUAL KAFKA OUTPUT та повідомлення останнього batch_id без повторного надсилання подій.

У DBeaver виконайте запити з `data/view_results.sql`. Таблиця `athlete_avg_stats` містить повні накопичувальні знімки; для підсумку беріть лише максимальний batch_id. Не підсумовуйте event_count між різними батчами.

## Реалізація

- `src/bio.py`: етапи 1–2, JDBC читання та очищення.
- `src/mysql_to_kafka.py`: етап 3, публікація початкових подій.
- `src/streaming_pipeline.py`: читання Kafka, JSON schema, join, середні, foreachBatch у два призначення.
- `src/read_results.py`: друк результатів із вихідного Kafka топіка.
- `src/check_environment.py`: допоміжна перевірка; основний Compose запускає streaming_pipeline.py.

Групування: sport, medal, sex, country_noc. Країна береться з результату виступу. Порожня медаль — No medal. Середні рахуються за виступами, event_count не є кількістю унікальних атлетів. Час Spark — UTC. Біографії є статичним знімком на момент запуску.

## Перевірений результат

Початковий прогін: 155861 біографія, 104151 після очищення, 316834 події, 226884 виступи після join, 10879 груп. Незалежний SQL розрахунок підтвердив усі групи та обидва середніх без розбіжностей.

`foreachBatch` і обидва sinks мають семантику at least once: при частковому збої повторна спроба може створити копію знімка. Kafka та MySQL не об'єднані спільною транзакцією.

## Матеріали здачі

`part1_results.docx` — опис і два скриншоти. Оригінали: `screenshots/part1_mysql_results.png` та `screenshots/part1_kafka_results.png`.

## Перевірка запуску з нуля

29 листопада 2026 року виконано окремий запуск із новими порожніми томами та іншими портами. Автоімпорт дав 155861 та 316834 рядки; Kafka отримала 316834 події. Фінальний знімок: 10879 груп і 226884 виступи. Незалежний SQL підтвердив усі 10879 груп із нульовими розбіжностями обох середніх. Вихідний Kafka топік містив 52188 повідомлень усіх знімків. Тестові контейнери зупинено; основні контейнери та їхні дані не змінювалися.

