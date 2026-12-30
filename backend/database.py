from .spec import fn, module, sql, task

schema = """В стенде уже запущен PostgreSQL. Введи psql, затем \\dt для списка таблиц, \\d orders для структуры и \\q для выхода. В schema.sql есть полное описание и данные. В clients лежат id и name. В orders находятся id, client_id, amount в копейках, status и day типа date. У некоторых клиентов нет заказов. В stock лежат id и qty. Все примеры относятся к учебной схеме этого курса."""
module(
    21,
    "PostgreSQL",
    "Запросы сервиса заказов",
    "Извлекай данные без дубликатов, потерь и случайной сортировки.",
    """В clients хранятся id и name. В orders находятся id, client_id, amount в копейках, status и day типа date. Одна строка описывает заказ. Открой psql, посмотри список таблиц через \\dt и структуру заказов через \\d orders. В schema.sql есть начальные данные. Выйди через \\q. Для проверки оставь один запрос в answer.sql, посмотреть результат можно через psql -f answer.sql.

Перед соединением определи, чему должна соответствовать одна строка ответа. Для отчёта по клиентам начни с clients. Для истории оплат нужны отдельные заказы. Если сначала соединить заказ с тремя позициями и затем сложить суммы заказов, платёж попадёт в выручку три раза. DISTINCT по сумме тоже ошибочен. Два разных заказа могут стоить одинаково. Сначала агрегируй позиции до одной строки на заказ.

Для поиска клиентов без оплат подходит NOT EXISTS с подзапросом, который ищет paid для текущего клиента. У клиента могут быть отмены или вообще не быть заказов. В обоих случаях подзапрос пуст. Для общей сводки сохрани все заказы через LEFT JOIN, посчитай COUNT(o.id) и отфильтруй только значения внутри SUM с помощью FILTER (WHERE status = 'paid'). COALESCE заменит отсутствующий итог нулём.

Группировка по day возвращает только даты, которые встречаются в источнике. Для отчёта без разрывов создай календарь. Например, DATE '2026-01-01' + n для n из generate_series(0, 4) даёт пять дат, включая обе границы. Слева поставь календарь, справа — сгруппированные по дню оплаты. Используй LEFT JOIN. Фильтр статуса после соединения удалил бы пустые дни.

Оконная функция вычисляет результат по связанным строкам, сохраняя исходные строки. В ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY day DESC, id DESC) нумерация начинается заново для каждого клиента. Первой становится самая поздняя дата, при совпадении дат выбирается больший id. WHERE выполняется раньше оконных функций. Чтобы отобрать строку номер один, вычисли номер в подзапросе и отфильтруй во внешнем SELECT.

Для нарастающего итога по всем оплатам сначала оставь paid. Укажи в OVER порядок day, id и рамку ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW. Она включает все строки с начала до текущей. При сортировке только по дате стандартная рамка может включить сразу все платежи того же дня. LAG(amount) читает сумму предыдущей строки в порядке окна. У первой строки предыдущей нет, поэтому результат по умолчанию NULL. Для сравнения заказов одного клиента добавь PARTITION BY client_id.

Сначала получи суммы по клиентам через GROUP BY. Затем примени DENSE_RANK к итогам с сортировкой по сумме вниз. Для 500, 300, 300, 100 места равны 1, 2, 2, 3. RANK дал бы последней строке место 4. Если добавить уникальный client_id в сортировку самого окна, равенство исчезнет. Для стабильного показа добавь его только в итоговый ORDER BY.

Курсор хранит значения всех полей сортировки у последней выданной строки. В порядке day ASC, id ASC сравнение (day, id) > (дата, номер) сначала выбирает более поздние дни, а при равной дате требует больший номер. Для двух убывающих полей знак меняется на <. Смешанные направления требуют явного условия. Курсор задаёт границу, но не фиксирует снимок базы между запросами. Изменение поля сортировки может переместить заказ через эту границу.""",
    (
        "SELECT client_id,id,\n row_number() OVER (PARTITION BY client_id ORDER BY day,id) AS pos\nFROM orders ORDER BY client_id,day,id;",
        "Порядковый номер начинается с 1 у каждого клиента. Заказы с одинаковым днём упорядочены по ID.",
    ),
    "Когда COUNT(*) даст 1 для клиента без заказов?",
    "После LEFT JOIN останется строка с NULL на правой стороне. Считай COUNT(o.id).",
    "pg",
)
sql(
    "missing",
    "Без оплаты",
    "Верни id клиентов без единого paid по возрастанию, включая клиентов без заказов.\nПример\nУ 5 только заказ new, у 6 нет заказов, у 7 есть paid и cancelled. Верни 5 и 6, по одному числу в строке.",
    "Отсутствие оплаты отличается от наличия неоплаченного заказа.",
    "Для каждого клиента проверь NOT EXISTS.",
    """SELECT c.id FROM clients c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.client_id=c.id AND o.status='paid')
ORDER BY c.id;""",
)
sql(
    "summary",
    "Сводка с нулём",
    "Для каждого клиента верни три столбца — id клиента, количество заказов всех статусов, сумму amount только по paid. Если оплат нет, сумма равна 0. Для клиента без заказов нужны два нуля. Порядок по возрастанию id клиента.\nПример\nУ клиента 8 одна оплата на 90 и отмена на 30. У 9 нет заказов. Нужны строки (8, 2, 90) и (9, 0, 0).",
    "Условия для разных агрегатов могут различаться в одной строке.",
    "Сочетай LEFT JOIN, FILTER и COALESCE.",
    """SELECT c.id,count(o.id),coalesce(sum(o.amount) FILTER (WHERE o.status='paid'),0)
FROM clients c LEFT JOIN orders o ON o.client_id=c.id
GROUP BY c.id ORDER BY c.id;""",
)
sql(
    "last",
    "Последний статус",
    "Для каждого клиента с заказами выведи client_id, id и status последнего заказа по day, при равенстве по максимальному id. Сортируй по client_id.\nПример\nКлиент 8 оформил 10 и 12 в последний день. У 12 статус new. Нужна строка (8, 12, new), даже если 10 уже оплачен.",
    "MAX(day) не определяет однозначно всю строку.",
    "В PostgreSQL подходит DISTINCT ON с соответствующим началом ORDER BY.",
    """SELECT DISTINCT ON (client_id) client_id,id,status
FROM orders ORDER BY client_id,day DESC,id DESC;""",
)
sql(
    "running",
    "Накопительная выручка",
    "Для каждого paid верни id и накопительную сумму всех оплат до этой строки включительно по day, id. Вывод в том же порядке.\nПример\nОплаты 7 и 9 в один день на 30 и 50 дают строки (7, 30) и (9, 80), если раньше оплат не было.",
    "Окно без PARTITION охватывает все выбранные платежи.",
    "Добавь OVER к SUM.",
    """SELECT id,sum(amount) OVER (ORDER BY day,id ROWS UNBOUNDED PRECEDING)
FROM orders WHERE status='paid' ORDER BY day,id;""",
)
sql(
    "lag",
    "Разница с предыдущим",
    "Для каждого заказа независимо от статуса верни его id и разность текущей суммы amount и предыдущей суммы того же клиента. Определи предыдущую строку по возрастанию day, затем id. Для первой строки клиента верни NULL во втором столбце. Итог отсортируй по возрастанию id заказа.\nПример\nУ одного клиента последовательно идут заказы 7 на 100 и 8 на 65. Ответ — (7, NULL), (8, −35). Для другого клиента история начинается заново.",
    "LAG возвращает значение из предыдущей строки окна без самостоятельного соединения.",
    "Вычти lag(amount) OVER (...).",
    """SELECT id,amount-lag(amount) OVER (PARTITION BY client_id ORDER BY day,id)
FROM orders ORDER BY id;""",
)
sql(
    "days",
    "Дни без продаж",
    "Покажи все дни с 1 по 5 января 2026 включительно как date и сумму paid за каждый, с нулями. По дате.\nПример\nЕсли 4 января были только отмены, в отчёте всё равно должна быть строка (2026-01-04, 0).",
    "Если в таблице нет строки с датой, GROUP BY не создаст её. Нужен отдельный календарь.",
    "Сгенерируй пять дат через generate_series и прибавление числа к date.",
    """WITH days AS (SELECT date '2026-01-01'+n AS day FROM generate_series(0,4) n)
SELECT d.day,coalesce(sum(o.amount),0)
FROM days d LEFT JOIN orders o ON o.day=d.day AND o.status='paid'
GROUP BY d.day ORDER BY d.day;""",
)
sql(
    "cursor",
    "Постраничный API",
    "В таблице orders прочитай следующую страницу после пары (2026-01-02, 2). Выведи только day и id максимум трёх заказов любых статусов. Сортируй по дате, затем по id, оба по возрастанию. Саму граничную строку пропусти.\nПример\nЗаказ 2 за 2 января уже показан. Следующей может быть строка (2026-01-02, 5). Заказ 1 за 3 января идёт позже неё.",
    "Сравнение пары в PostgreSQL лексикографическое. При сортировке в обратную сторону меняется и знак.",
    "Сравни две строки из двух полей в WHERE.",
    """SELECT day,id FROM orders WHERE (day,id) > (date '2026-01-02',2)
ORDER BY day,id LIMIT 3;""",
)
sql(
    "rank",
    "Лидеры продаж",
    "Выведи client_id, сумму paid и плотный ранг по убыванию этой суммы. Только клиенты с оплатой. При равенстве ранг общий. Вывод по рангу, затем client_id.\nПример\nИтоговые суммы клиентов 2, 5 и 9 равны 500, 500 и 300. Результат — (2, 500, 1), (5, 500, 1), (9, 300, 2).",
    "Сначала сгруппируй суммы. DENSE_RANK не оставляет пропусков после одинаковых мест.",
    "Включи в окно только сумму, без id.",
    """WITH totals AS (SELECT client_id,sum(amount) total FROM orders WHERE status='paid' GROUP BY client_id)
SELECT client_id,total,dense_rank() OVER (ORDER BY total DESC) AS place
FROM totals ORDER BY place,client_id;""",
)

module(
    22,
    "PostgreSQL",
    "Схема, индексы и миграции",
    "Спроектируй ограничения и измени работающую схему без потери данных.",
    """Схема определяет столбцы, типы и ограничения, которым должны соответствовать все записи. В psql команда \\d orders покажет структуру таблицы, а SELECT * FROM orders ORDER BY id; — данные. В schema.sql записано исходное состояние лаборатории. Перед изменением проверь оба представления. Шесть корректных заказов сами по себе не доказывают, что база запретит некорректный седьмой.

Миграция — воспроизводимое изменение схемы или данных. Для позиции заказа нужно различать три правила. PRIMARY KEY (order_id, sku) запрещает повтор пары. REFERENCES проверяет наличие родителя. CHECK (qty > 0) запрещает неположительное количество, а NOT NULL исключает пропуск. Каждое правило проверяй отдельным примером, где выполнены все остальные. Иначе отказ по неверной ссылке можно ошибочно принять за подтверждение проверки количества.

При добавлении ограничения PostgreSQL обычно проверяет и старые данные. До изменения статусов посчитай строки по каждому текущему значению. Если добавляешь обязательную валюту, заранее определи, известна ли она для прошлых заказов. ADD COLUMN с постоянным DEFAULT сразу задаёт значение для них. Изменение DEFAULT уже существующей колонки действует на будущие вставки и не исправляет старые строки. Для большого объёма заранее оцени длительность блокировок и совместимость со старой версией приложения.

Две транзакции могут одновременно не найти действующей записи и попытаться добавить её. Уникальный индекс проверяет конфликт при записи, в том числе с незавершённой транзакцией. Вторая вставка может ждать решения первой. Частичный уникальный индекс с WHERE проверяет только выбранные строки. Это позволяет сохранить историю отмен и одновременно запретить два активных экземпляра. При UPDATE строка тоже может войти в проверяемое множество.

B-tree сортирует составные ключи слева направо. Для выборки по клиенту с сортировкой по дате и номеру сначала удобно расположить client_id, затем day и id. По фиксированному клиенту можно читать записи по порядку и остановиться после LIMIT. Цена такого ускорения — место, дополнительная работа при изменениях и обслуживание индекса. На маленькой таблице последовательное чтение всех строк часто дешевле.

CREATE VIEW сохраняет определение SELECT под именем. При чтении обычного представления PostgreSQL выполняет запрос с учётом видимых в этой транзакции данных. Если заказ стал оплаченным, он попадёт в следующий подходящий отчёт без отдельной загрузки. Материализованное представление хранит вычисленные строки и требует обновления. Выбор зависит от стоимости расчёта и допустимой задержки отчёта.

В migration.sql оставь изменения текущего задания без управления внешней транзакцией. Для ручной проверки в psql выполни BEGIN; затем на отдельной строке \\i migration.sql. Посмотри новую структуру и проверь допустимую запись. Перед заведомо неверной вставкой поставь SAVEPOINT probe; после ошибки выполни ROLLBACK TO probe; и продолжи. Заключительный ROLLBACK; вернёт исходную схему в этих упражнениях.""",
    (
        "EXPLAIN (ANALYZE, BUFFERS)\nSELECT id FROM orders WHERE client_id=1 ORDER BY day DESC,id DESC LIMIT 2;",
        "План показывает путь от источника данных к LIMIT. Оцени объём, реально обработанный до выдачи двух строк. План зависит от статистики и размера таблицы.",
    ),
    "Почему уникальный индекс на (user_id,active) неудобен для истории подписок?",
    "Он разрешает одну активную и только одну неактивную строку. Частичный уникальный индекс с WHERE active ограничит только активные.",
    "pg",
)


def migration(slug, title, goal, note, hint, answer, test):
    check = (
        """python3 - <<'PY_CHECK'
import psycopg
from pathlib import Path
with psycopg.connect() as c:
    q=c.execute
    original=q('select id,client_id,amount,status,day from orders order by id').fetchall()
    q(Path('migration.sql').read_text())
    assert q('select id,client_id,amount,status,day from orders order by id').fetchall()==original, 'Изменены существующие заказы'
    def rejects(sql):
        try:
            with c.transaction():
                q(sql)
        except psycopg.IntegrityError:
            return
        raise AssertionError('База приняла недопустимую запись: '+sql)
"""
        + "\n".join("    " + s for s in test.splitlines())
        + "\n    c.rollback()\nPY_CHECK"
    )
    task(
        slug,
        title,
        goal,
        note,
        hint,
        answer,
        check,
        file="migration.sql",
        starter="-- Миграция внутри транзакции\n",
    )


migration(
    "qty",
    "Позиции заказа",
    "Создай lines(order_id,sku,qty) с целыми полями. Первичный ключ — пара order_id,sku. Ссылка на orders(id) обязательна. qty обязательно и строго положительно.\nПример\nДля существующих заказов 1 и 2 позиции (1, 7, 2) и (2, 7, 1) совместимы. Ещё одна (1, 7, 5) нарушит уникальность. Нулевое количество запрещено.",
    "Ограничение пары позволяет использовать один артикул в разных заказах.",
    "Используй PRIMARY KEY на уровне таблицы.",
    """CREATE TABLE lines(
 order_id int REFERENCES orders(id),
 sku int,
 qty int NOT NULL CHECK(qty>0),
 PRIMARY KEY(order_id,sku)
);""",
    """q('insert into lines values (1,1,1),(1,2,4),(2,1,3)')
assert q("select count(*) from pg_constraint where conrelid='lines'::regclass and contype in ('p','f')").fetchone()==(2,)
for s in ('1,1,3','99,1,1','2,2,0','2,2,-1','2,2,null','null,2,1','2,null,1'):rejects('insert into lines values ('+s+')')""",
)
migration(
    "status",
    "Допустимые статусы",
    "Разреши в orders.status только new, paid, cancelled, shipped. Сохрани данные.\nПример\nПереход new → shipped разрешён. Статус unknown должен отклоняться самой базой и при вставке, и при обновлении.",
    "Проверка допустимого множества и проверка переходов между статусами решают разные задачи.",
    "Добавь CHECK с IN.",
    "ALTER TABLE orders ADD CONSTRAINT valid_status CHECK(status IN ('new','paid','cancelled','shipped'));",
    """q("update orders set status='shipped' where id=1")
rejects("update orders set status='unknown' where id=2")
rejects("insert into orders values(20,1,100,'unknown',current_date)")""",
)
migration(
    "currency",
    "Новая валюта",
    "Добавь столбец currency типа text. Существующим и новым заказам по умолчанию присвой RUB, запрети NULL. Разреши явный EUR.\nПример\nСтарый заказ получает RUB. Новый без указания валюты тоже получает RUB. Явное значение EUR допустимо, NULL — нет.",
    "В реальной системе валюту исторической операции нужно подтвердить по источнику. Здесь для всех старых строк задан RUB.",
    "Используй DEFAULT и NOT NULL.",
    "ALTER TABLE orders ADD COLUMN currency text NOT NULL DEFAULT 'RUB';",
    """assert q("select distinct currency from orders").fetchall()==[('RUB',)]
q("insert into orders(id,client_id,amount,status,day) values(21,1,2,'paid',current_date)")
assert q('select currency from orders where id=21').fetchone()==('RUB',)
q("update orders set currency='EUR' where id=1")
rejects('update orders set currency=null where id=2')""",
)
migration(
    "idx",
    "Индекс ленты",
    "Создай B-tree feed для orders по client_id ASC, day DESC, id DESC. Без фильтра.\nПример\nДля одного клиента сначала идут более поздние дни. При двух заказах за один день первым идёт больший id.",
    "Фильтрация клиента предшествует упорядочиванию. Такой индекс подходит для короткой страницы.",
    "Укажи DESC для двух последних ключей.",
    "CREATE INDEX feed ON orders(client_id, day DESC, id DESC);",
    """s=q("select indexdef from pg_indexes where tablename='orders' and indexname='feed'").fetchone()
assert s and 'using btree (client_id, day desc, id desc)' in s[0].lower() and ' where ' not in s[0].lower()""",
)
migration(
    "unique",
    "Единственная открытая корзина",
    "В orders запрети два одновременных заказа new у одного клиента. Заказы других статусов не должны участвовать в проверке. Правило должно действовать при INSERT и UPDATE, в том числе из разных соединений.\nПример\nКлиент 8 может иметь три paid и один new. Второй new для него отклоняется. Для клиента 9 свой new допустим.",
    "Проверка SELECT перед INSERT допускает гонку конкурирующих запросов. Уникальность обеспечивает база.",
    "Создай уникальный индекс только для новых заказов.",
    "CREATE UNIQUE INDEX one_new ON orders(client_id) WHERE status='new';",
    """q("insert into orders values(20,1,2,'new',current_date),(21,1,5,'paid',current_date),(22,1,6,'paid',current_date)")
rejects("insert into orders values(23,1,5,'new',current_date)")
rejects("update orders set status='new' where id=21")
q("insert into orders values(25,4,5,'new',current_date)")
q("update orders set status='cancelled' where id=20")
q("insert into orders values(24,1,6,'new',current_date)")""",
)
migration(
    "view",
    "Контракт для отчёта",
    "Создай обычное представление paid_daily(day,revenue) с суммой paid по каждому дню оплат. Только дни с оплатой.\nПример\nДве оплаты 30 и 70 в один день дают одну строку с суммой 100. После перевода первой в cancelled представление должно показать 70.",
    "Обычное представление хранит запрос. Новая оплата отразится при следующем чтении.",
    "Сгруппируй по day после WHERE.",
    "CREATE VIEW paid_daily AS SELECT day,sum(amount) AS revenue FROM orders WHERE status='paid' GROUP BY day;",
    """for i in [1,2]:
    assert q("select day,revenue from paid_daily order by day").fetchall()==q("select day,sum(amount) from orders where status='paid' group by day order by day").fetchall()
    q("update orders set status='paid' where id=2")""",
)

module(
    23,
    "PostgreSQL",
    "Конкуренция и транзакции",
    "Свяжи Python с PostgreSQL и защити остатки от гонок.",
    schema
    + """На складе пять единиц товара, восемь человек одновременно нажали «Купить». Правильная проверка должна увидеть пять успешных ответов и ноль на складе. Если все восемь получили успех, один только нулевой остаток не доказывает правильности продажи.

PostgreSQL хранит строки в таблицах. В заданиях соединение conn уже передано в функцию. Метод execute выполняет SQL. Для значения используй %s в тексте запроса и передай параметры отдельно вторым аргументом. Одиночный параметр в кортеже записывают как (name,) с запятой. Тогда апостроф в имени останется частью данных. Метод fetchone возвращает кортеж или None, если строк нет. Отличай отсутствие строки от (0,). Когда имена совпадают, получить минимальный id поможет ORDER BY id с LIMIT 1.

Представь остаток 1. Два клиента могут прочитать его до любого изменения. Поэтому условие достаточного остатка должно участвовать в самом UPDATE. В обычном режиме Read Committed вторая запись в ту же строку дождётся первой транзакции. После её успешной фиксации PostgreSQL повторно проверит условие на новой версии. Если остатка уже нет, изменится ноль строк. Число изменённых строк доступно в rowcount. Для получения нового значения прямо из запроса нужен RETURNING.

У запроса на списание есть ключ операции. В таблице requests он уникален. INSERT с ON CONFLICT DO NOTHING позволяет одному запросу создать запись, а остальным заметить конфликт без замены суммы. Если вставки не было, сравни сохранённую сумму с полученной. Одинаковый ключ на 100 и на 200 обозначает конфликт намерений. Считать второе обращение подтверждённым опасно.

Завершением общей транзакции управляет вызывающий код. Не делай commit внутри функции. Если SQL нарушил ограничение, одного except недостаточно. В уже открытой транзакции блок with conn.transaction() создаёт точку сохранения. Помести одну попытку внутрь, а psycopg.IntegrityError перехватывай снаружи блока. Тогда при ошибке блок успеет откатить только эту попытку. Работа, сделанная вызывающим кодом до неё, сохранится.

Два обработчика хотят взять старейшее событие. Первый захватывает строку через FOR UPDATE. Другой с SKIP LOCKED пропустит её и сможет обработать следующую. При выборе нужны и условие по sent, и порядок по id. Если все подходящие записи заняты, результат пуст, хотя работа в очереди есть. В psql посмотри структуру через команду \\d events. После эксперимента с BEGIN закончи транзакцию через ROLLBACK, чтобы не оставить блокировки.""",
    (
        "import psycopg\nwith psycopg.connect() as conn:\n    row = conn.execute('SELECT qty FROM stock WHERE id=%s',(1,)).fetchone()\n    print(row)",
        "В исходной базе получишь (5,). Выход из блока соединения фиксирует успешную транзакцию или откатывает её при исключении.",
    ),
    "Почему сеть внутри транзакции может замедлить соседние запросы?",
    "Блокировки остаются до завершения транзакции. Медленный внешний ответ продлевает ожидание конкурентов и занимает соединение.",
    "pg",
)

reset = """import psycopg
with psycopg.connect() as seed:
    seed.execute("TRUNCATE events,requests,orders,stock RESTART IDENTITY")
    seed.execute("INSERT INTO stock VALUES(1,5),(2,0); INSERT INTO orders VALUES(1,1,100,'paid',current_date),(2,2,200,'new',current_date)")
"""


def dbfn(slug, title, goal, note, hint, sig, body, tests):
    fn(
        slug,
        title,
        goal,
        note,
        hint,
        sig,
        body,
        "import psycopg\nwith psycopg.connect() as c:\n    q=c.execute\n"
        + "\n".join("    " + s for s in tests.splitlines()),
        "import psycopg",
        before=reset,
    )


dbfn(
    "lookup",
    "Поиск по имени",
    "lookup(conn,name) возвращает id клиента с точным именем или None. Имя может содержать апостроф. При совпадениях выбери наименьший id.",
    "Параметр передаёт значение отдельно от текста запроса.",
    "Используй fetchone и проверь отсутствие результата.",
    "lookup(conn, name)",
    """row=conn.execute("SELECT id FROM clients WHERE name=%s ORDER BY id LIMIT 1",(name,)).fetchone()
return row[0] if row else None""",
    """q("insert into clients values (17,%s),(18,%s)",("O'Neil","O'Neil"))
assert lookup(c,"O'Neil")==17 and lookup(c,'Ada')==1 and lookup(c,'Nobody') is None
c.rollback()""",
)
dbfn(
    "reserve",
    "Списание остатка",
    "reserve(conn,sku,n) уменьшает qty на положительное n и возвращает остаток. При нехватке, отсутствии или n ≤ 0 верни None без изменений. Не фиксируй транзакцию.",
    "Возврат нуля означает успешную продажу последней единицы. None означает отказ.",
    "Обнови строку только при qty >= n и получи RETURNING qty.",
    "reserve(conn, sku, n)",
    """if n<=0: return None
row=conn.execute("UPDATE stock SET qty=qty-%s WHERE id=%s AND qty>=%s RETURNING qty",(n,sku,n)).fetchone()
return row[0] if row else None""",
    """assert reserve(c,1,2)==3 and reserve(c,1,4) is None and reserve(c,1,-1) is None
assert reserve(c,99,1) is None and reserve(c,1,3)==0
assert q('select qty from stock where id=1').fetchone()==(0,)
c.rollback()
assert q('select qty from stock where id=1').fetchone()==(5,)""",
)
dbfn(
    "race",
    "Гонка покупателей",
    "buy(conn) пытается списать 1 единицу stock.id=1. Верни bool успеха. Из восьми конкурентных вызовов при пяти единицах ровно пять должны пройти. Commit оставь вызывающему коду.",
    "Проверка создаёт восемь независимых соединений и выпускает потоки одновременно. Инвариант важнее конкретного порядка.",
    "Примени условный UPDATE и проверь rowcount.",
    "buy(conn)",
    """return conn.execute("UPDATE stock SET qty=qty-1 WHERE id=1 AND qty>0").rowcount==1""",
    """from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
b=Barrier(8,timeout=5)
def run(i):
    with psycopg.connect() as db:
        b.wait()
        return buy(db)
with ThreadPoolExecutor(8) as pool:
    values=list(pool.map(run,range(8)))
assert sum(x is True for x in values)==5 and sum(x is False for x in values)==3, values
assert q('select qty from stock where id=1').fetchone()==(0,)""",
)
dbfn(
    "key",
    "Идемпотентная запись",
    "record(conn,key,amount) работает с requests(key,amount). Верни 'new' при первом сохранении, 'same' для точного повтора, 'conflict' для того же ключа с другой суммой. Не меняй исходное значение.",
    "Один ключ связывается с одним содержимым. Простое игнорирование конфликта не позволяет отличить разные запросы.",
    "INSERT ON CONFLICT DO NOTHING, затем чтение по ключу.",
    "record(conn, key, amount)",
    '''cur=conn.execute("INSERT INTO requests VALUES (%s,%s) ON CONFLICT DO NOTHING",(key,amount))
if cur.rowcount: return "new"
old=conn.execute("SELECT amount FROM requests WHERE key=%s",(key,)).fetchone()[0]
return "same" if old==amount else "conflict"''',
    """assert [record(c,'a',x) for x in (4,4,8)]==['new','same','conflict']
assert record(c,'b',8)=='new' and q('select * from requests order by key').fetchall()==[('a',4),('b',8)]""",
)
dbfn(
    "savepoint",
    "Частичный отказ",
    "insert_many(conn,pairs) вставляет пары (key,amount) в requests по очереди. Пропускай дубли ключа и неположительные суммы. Верни число добавленных. Сохрани предшествующую работу вызывающего кода.",
    "Вложенная транзакция ограничивает область отката. Перехвати IntegrityError снаружи вложенного блока.",
    "Используй with conn.transaction() для каждой пары.",
    "insert_many(conn, pairs)",
    """count=0
for key,value in pairs:
    try:
        with conn.transaction():
            conn.execute("INSERT INTO requests VALUES (%s,%s)",(key,value))
        count+=1
    except psycopg.IntegrityError:
        continue
return count""",
    """q("insert into requests values('old',1)")
assert insert_many(c,[('a',2),('old',4),('b',0),('c',7)])==2
assert q("select * from requests order by key").fetchall()==[('a',2),('c',7),('old',1)]
c.rollback()
assert q('select count(*) from requests').fetchone()==(0,)""",
)
dbfn(
    "lock",
    "Занятая работа",
    "claim(conn) возвращает id самого раннего незаблокированного неотправленного события events по id и удерживает на нём блокировку до завершения транзакции. Если нет доступных, верни None.",
    "SKIP LOCKED удобен для очереди. В обычной отчётности он может дать неполную картину.",
    "Выбери LIMIT 1 FOR UPDATE SKIP LOCKED.",
    "claim(conn)",
    """row=conn.execute("SELECT id FROM events WHERE NOT sent ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
return row[0] if row else None""",
    """q("insert into events(order_id) values(1),(2)")
c.commit()
with psycopg.connect() as other:
    other.execute("set lock_timeout='500ms'")
    assert claim(c)==1 and claim(other)==2
    other.rollback()
    c.rollback()
    q('update events set sent=true')
    assert claim(c) is None""",
)
