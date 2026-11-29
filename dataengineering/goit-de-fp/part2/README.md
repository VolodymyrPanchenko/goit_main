# Частина 2 — Batch Data Lake

## Запуск

Потрібні Docker Desktop у режимі Linux containers та інтернет для образів, Python залежностей і завантаження CSV із GoIT. Усі команди виконуються з папки part2. Частина 1 для роботи не потрібна.

Перший запуск або перебудова образу:

```powershell
docker compose up --build
```

Звичайний повторний запуск:

```powershell
docker compose up
```

Ініціалізація виконується автоматично: PostgreSQL → підготовка прав на томи → міграція Airflow і створення користувача → webserver та scheduler.

Airflow UI: http://localhost:18082. Логін: airflow. Пароль: airflow.

1. У списку DAG знайдіть part2_project_solution. Новий файл може з'являтися до 5 хвилин.
2. Увімкніть DAG перемикачем і натисніть Trigger DAG.
3. У Graph перевірте послідовність landing_to_bronze → bronze_to_silver → silver_to_gold.
4. Дочекайтеся success усіх трьох задач в одному запуску.
5. Для логів натисніть квадратик конкретного запуску задачі та відкрийте Logs. Натискання лише на назву задачі не вибирає її конкретний запуск.

Розклад відсутній: schedule=None. Запуск ручний. Одночасно дозволено лише один запуск цього DAG.

## Етапи

| Файл | Обробка | Результат |
|---|---|---|
| jobs/landing_to_bronze.py | Завантаження обох CSV з https://ftp.goit.study/neoversity/, перевірка заголовків та кількості записів | landing/*.csv та bronze/{table} у Parquet |
| jobs/bronze_to_silver.py | UDF очищення кожної текстової колонки, збереження NULL, дедублікація повних рядків | silver/{table} у Parquet |
| jobs/silver_to_gold.py | Числові height і weight, inner join за athlete_id, середні за sport, medal, sex, country_noc | gold/avg_stats у Parquet |
| dags/project_solution.py | Послідовний запуск трьох SparkSubmitOperator | DAG part2_project_solution |

Spark працює в local[2], з Java 17 і PySpark 3.5.7. Airflow 2.10.5 з LocalExecutor використовує PostgreSQL для метаданих. spark_default заданий через змінну AIRFLOW_CONN_SPARK_DEFAULT; створювати connection вручну не потрібно.

Дані лежать у контейнері /opt/airflow/data, у томі lake_data. Там є landing, bronze, silver та gold. Це не папка data на Windows. Логи зберігаються в окремому томі airflow_logs; метадані — postgres_data.

## Очікувані повідомлення

- LANDING TO BRONZE PASSED: both tables verified
- BRONZE TO SILVER PASSED: both tables verified
- SILVER TO GOLD PASSED

Кожний етап читає записаний Parquet назад і порівнює кількість рядків та всі значення. Остаточний DataFrame виводиться через show() у логах Airflow.

## Перевірений результат

| Показник | Значення |
|---|---:|
| Біографії у bronze та silver | 155861 |
| Результати у bronze | 316834 |
| Результати у silver | 315626 |
| Видалені дублікати результатів | 1208 |
| Біографії з числовими height і weight після silver | 105090 |
| Виступи після join | 229373 |
| Групи у gold | 10916 |

Незалежний розрахунок через PyArrow та Python Decimal без Spark підтвердив усі 10916 груп: 0 розбіжностей середніх і кількості виступів, 0 пропущених, зайвих чи повторних груп, timestamp заповнений у всіх рядках.

Очищення з навчального матеріалу видаляє пробіли та символи поза заданим набором. Наприклад, Alpine Skiing стає AlpineSkiing. Очищення застосовується також до текстових height і weight, тому деякі початково нечислові записи стають числовими. Через це та дедублікацію результати відрізняються від частини 1. gold обчислюється саме за очищеним silver. Середні зважені за виступами; event_count рахує виступи, а не унікальних атлетів. country_noc береться з результату виступу. Відсутня медаль — No medal. Час Spark та логів — UTC.

## Повторний запуск і зупинка

Новий Trigger DAG повторно завантажує CSV і перезаписує bronze, silver та gold у режимі overwrite, без накопичення копій. Timestamp gold змінюється. Поточні скрипти не підтримують історію версій шарів.

Ctrl+C у терміналі Compose або команда docker compose stop зупиняє сервіси, зберігаючи томи. Не використовуйте docker compose down -v для звичайної зупинки: це видалить дані та історію Airflow.

## Матеріали здачі

- part2_results.docx — результати та чотири скриншоти.
- screenshots/part2_bronze_results.png
- screenshots/part2_silver_results.png
- screenshots/part2_gold_results.png
- screenshots/part2_dag_graph.png

Перевірочний DAG part2_check_environment і jobs/check_spark.py — допоміжні; вони не входять до трьох задач основного DAG.
