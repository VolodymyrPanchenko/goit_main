# Apache Airflow homework: Olympic medal counts

Локальний проєкт запускає два контейнери: MySQL завантажує CSV, а Airflow запускає DAG `olympic_medal_counts`.

## Запуск

У PowerShell відкрийте папку `olympic-airflow` і виконайте:

```powershell
docker compose up -d
docker compose ps
```

Airflow UI: http://localhost:8081. CSV імпортується під час першого старту MySQL у порожньому томі. Перевірити кількість рядків можна командою:

```powershell
docker compose exec mysql mysql -uroot -proot -D olympic_dataset -e "SELECT COUNT(*) AS rows_loaded FROM athlete_event_results;"
```

## Запуск DAG

У UI натисніть **Trigger DAG** для запуску зі стандартною затримкою 5 секунд. Щоб задати конфігурацію вручну в PowerShell, відкрийте shell контейнера:

```powershell
docker compose exec airflow bash
```

У shell контейнера запустіть DAG із потрібною затримкою:

```bash
airflow dags trigger --conf '{"delay_seconds": 5}' olympic_medal_counts
airflow dags trigger --conf '{"delay_seconds": 35}' olympic_medal_counts
exit
```

Затримка понад 30 секунд призводить до тайм-ауту `SqlSensor`, якщо найновіший запис старший за 30 секунд.

## Перевірка записів

```powershell
docker compose exec mysql mysql -uroot -proot -D olympic_dataset -e "SELECT * FROM medal_counts ORDER BY id;"
```

Щоб заново ініціалізувати MySQL і повторно імпортувати CSV, виконайте `docker compose down -v`, а потім `docker compose up -d`. Команда `down -v` видаляє локальний том бази.
