from .spec import module, sql, task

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
sql(
    "entry",
    "Суммы по статусам",
    "Сгруппируй заказы по status. Верни статус, число заказов и сумму amount в этом статусе. Статусы без заказов не добавляй. Сортируй по статусу по возрастанию.\nПример\nДва paid на 100 и 300 и один new на 50 дают (paid, 2, 400) и (new, 1, 50).",
    "Одна строка заказа уже относится к одному статусу.",
    "GROUP BY status, затем count(*) и sum(amount).",
    "SELECT status,count(*),sum(amount) FROM orders GROUP BY status ORDER BY status;",
)
sql(
    "exam",
    "Средний чек покупателя",
    "Для каждого клиента хотя бы с одной оплатой верни client_id, число оплаченных заказов и средний чек по оплаченным заказам, округлённый до двух знаков. Клиенты без оплат не входят. Сортируй по client_id.\nПример\nКлиент с оплатами 100 и 300 даёт (client_id, 2, 200.00).",
    "Сначала отфильтруй paid, затем группируй по клиенту.",
    "WHERE status='paid', GROUP BY client_id, round(avg(amount),2).",
    "SELECT client_id,count(*),round(avg(amount),2) FROM orders WHERE status='paid' GROUP BY client_id ORDER BY client_id;",
)

module(
    22,
    "PostgreSQL",
    "Схема, индексы и миграции",
    "Спроектируй ограничения и измени работающую схему без потери данных.",
    """Схема определяет столбцы, типы и ограничения, которым должны соответствовать все записи. В psql команда \\d orders покажет структуру таблицы, а SELECT * FROM orders ORDER BY id; — данные. В schema.sql записано исходное состояние лаборатории. Перед изменением проверь оба представления. Шесть корректных заказов сами по себе не доказывают, что база запретит некорректный седьмой.

Миграция — воспроизводимое изменение схемы или данных. Для позиции заказа нужно различать три правила. PRIMARY KEY (order_id, sku) запрещает повтор пары. REFERENCES проверяет наличие родителя. CHECK (qty > 0) запрещает неположительное количество, а NOT NULL исключает пропуск. У пары (order_id, sku) есть важное свойство. Строки (1, 7), (1, 8) и (2, 7) совместимы. Ограничение UNIQUE на каждом столбце по отдельности отвергло бы две последние строки. А один UNIQUE на паре без NOT NULL допускает пропуски. Первичный ключ делает каждый компонент обязательным и задаёт идентификатор строки. Каждое правило проверяй отдельным примером, где выполнены все остальные. Иначе отказ по неверной ссылке можно ошибочно принять за подтверждение проверки количества.

При добавлении ограничения PostgreSQL обычно проверяет и старые данные. До изменения статусов посчитай строки по каждому текущему значению. Если добавляешь обязательную валюту, заранее определи, известна ли она для прошлых заказов. ADD COLUMN с постоянным DEFAULT сразу задаёт значение для них. Изменение DEFAULT уже существующей колонки действует на будущие вставки и не исправляет старые строки. Для большого объёма заранее оцени длительность блокировок и совместимость со старой версией приложения.

Две транзакции могут одновременно не найти действующей записи и попытаться добавить её. Уникальный индекс проверяет конфликт при записи, в том числе с незавершённой транзакцией. Вторая вставка может ждать решения первой. Частичный уникальный индекс с WHERE проверяет только выбранные строки. Это позволяет сохранить историю отмен и одновременно запретить два активных экземпляра. При UPDATE строка тоже может войти в проверяемое множество.

B-tree сортирует составные ключи слева направо. Для выборки по клиенту с сортировкой по дате и номеру сначала удобно расположить client_id, затем day и id. По фиксированному клиенту можно читать записи по порядку и остановиться после LIMIT. Цена такого ускорения — место, дополнительная работа при изменениях и обслуживание индекса. На маленькой таблице последовательное чтение всех строк часто дешевле.

CREATE VIEW сохраняет определение SELECT под именем. При чтении обычного представления PostgreSQL выполняет запрос с учётом видимых в этой транзакции данных. Если заказ стал оплаченным, он попадёт в следующий подходящий отчёт без отдельной загрузки. Допустим, за день были две оплаты на 30 и 70. После отмены первой сумма становится 70. После отмены второй день исчезает из результата, если строки отбираются по статусу до группировки. Запрос с SUM(CASE ... ELSE 0 END) по всем заказам оставил бы день с нулевой суммой. Это другой контракт отчёта. Материализованное представление хранит вычисленные строки и требует обновления. Выбор зависит от стоимости расчёта и допустимой задержки отчёта.

В migration.sql оставь изменения текущего задания без управления внешней транзакцией. Сохрани исходные заказы и клиентов. При создании таблицы порядок объявления полей свободный. В составном ключе соблюдай порядок из условия, поскольку он определяет порядок ключей в индексе. Для ручной проверки в psql выполни BEGIN; затем на отдельной строке \\i migration.sql. Посмотри новую структуру и проверь допустимую запись. Перед заведомо неверной вставкой поставь SAVEPOINT probe; после ошибки выполни ROLLBACK TO probe; и продолжи. Заключительный ROLLBACK; вернёт исходную схему в этих упражнениях.""",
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
    clients=q('select * from clients order by id').fetchall()
    original=q('select id,client_id,amount,status,day from orders order by id').fetchall()
    q(Path('migration.sql').read_text())
    assert q('select id,client_id,amount,status,day from orders order by id').fetchall()==original, 'Изменены существующие заказы'
    assert q('select * from clients order by id').fetchall()==clients, 'Изменены данные клиентов'
    def structure(table, cols, key):
        actual=dict(q("SELECT column_name,data_type FROM information_schema.columns WHERE table_schema='public' AND table_name=%s",(table,)).fetchall())
        assert actual==cols, f'{table}. Сверь имена и типы полей. Ожидалось {cols}, получено {actual}'
        pk=q("SELECT a.attname FROM pg_constraint k CROSS JOIN LATERAL unnest(k.conkey) WITH ORDINALITY AS col(num,pos) JOIN pg_attribute a ON a.attrelid=k.conrelid AND a.attnum=col.num WHERE k.conrelid=%s::regclass AND k.contype='p' ORDER BY col.pos",(table,)).fetchall()
        assert [x[0] for x in pk]==key, f'{table}. Ожидается PRIMARY KEY ({", ".join(key)})'
        fk=q("SELECT 1 FROM pg_constraint k JOIN pg_attribute a ON a.attrelid=k.conrelid AND k.conkey=ARRAY[a.attnum] JOIN pg_attribute b ON b.attrelid=k.confrelid AND k.confkey=ARRAY[b.attnum] WHERE k.contype='f' AND k.convalidated AND k.conrelid=%s::regclass AND k.confrelid='public.orders'::regclass AND a.attname='order_id' AND b.attname='id'",(table,)).fetchone()
        assert fk, f'{table}. Требуется внешний ключ order_id на orders(id)'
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
    "Создай таблицу lines ровно с тремя столбцами order_id, sku и qty типа integer. Первичный ключ — пара order_id,sku. Ссылка на orders(id) обязательна. qty обязательно и строго положительно.\nПример\nДля существующих заказов 1 и 2 позиции (1, 7, 2) и (2, 7, 1) совместимы. Ещё одна (1, 7, 5) нарушит уникальность. Нулевое количество запрещено.",
    "Ограничение пары позволяет использовать один артикул в разных заказах.",
    "Используй PRIMARY KEY на уровне таблицы.",
    """CREATE TABLE lines(
 order_id int REFERENCES orders(id),
 sku int,
 qty int NOT NULL CHECK(qty>0),
 PRIMARY KEY(order_id,sku)
);""",
    """structure('lines',{'order_id':'integer','sku':'integer','qty':'integer'},['order_id','sku'])
q('insert into lines(order_id,sku,qty) values (1,1,1),(1,2,4),(2,1,3)')
for row in ('1,1,3','99,1,1','2,2,0','2,2,-1','2,2,null','null,2,1','2,null,1'):
    rejects('insert into lines(order_id,sku,qty) values ('+row+')')
rejects('update lines set qty=0 where order_id=2')""",
)
migration(
    "status",
    "Допустимые статусы",
    "Разреши в orders.status только new, paid, cancelled, shipped. Сохрани данные.\nПример\nПереход new → shipped разрешён. Статус unknown должен отклоняться самой базой и при вставке, и при обновлении.",
    "Проверка допустимого множества и проверка переходов между статусами решают разные задачи.",
    "Добавь CHECK с IN.",
    "ALTER TABLE orders ADD CONSTRAINT valid_status CHECK(status IN ('new','paid','cancelled','shipped'));",
    """for status in ('new','paid','cancelled','shipped'):
    q('update orders set status=%s where id=1',(status,))
for status in ('unknown','PAID','shipped ','','returned'):
    rejects(f"update orders set status='{status}' where id=2")
    rejects(f"insert into orders values(20,1,100,'{status}',current_date)")
rejects('update orders set status=null where id=2')""",
)
migration(
    "currency",
    "Новая валюта",
    "Добавь столбец currency типа text. Существующим и новым заказам по умолчанию присвой RUB, запрети NULL. Разреши явный EUR.\nПример\nСтарый заказ получает RUB. Новый без указания валюты тоже получает RUB. Явное значение EUR допустимо, NULL — нет.",
    "В реальной системе валюту исторической операции нужно подтвердить по источнику. Здесь для всех старых строк задан RUB.",
    "Используй DEFAULT и NOT NULL.",
    "ALTER TABLE orders ADD COLUMN currency text NOT NULL DEFAULT 'RUB';",
    """assert q("select pg_typeof(currency)::text from orders limit 1").fetchone()==('text',), 'Требуется тип text'
assert q("select distinct currency from orders").fetchall()==[('RUB',)], 'Сверь валюту старых заказов'
q("insert into orders(id,client_id,amount,status,day) values(21,1,2,'paid',current_date)")
q("insert into orders(id,client_id,amount,status,day,currency) values(22,1,2,'paid',current_date,'EUR')")
assert q('select currency from orders where id in (21,22) order by id').fetchall()==[('RUB',),('EUR',)], 'Проверь DEFAULT и явное значение EUR'
q("update orders set currency='EUR' where id=1")
rejects('update orders set currency=null where id=2')
rejects("insert into orders(id,client_id,amount,status,day,currency) values(23,1,2,'paid',current_date,null)")""",
)
migration(
    "idx",
    "Индекс ленты",
    "Создай B-tree feed для orders по client_id ASC, day DESC, id DESC. Без фильтра.\nПример\nДля одного клиента сначала идут более поздние дни. При двух заказах за один день первым идёт больший id.",
    "Фильтрация клиента предшествует упорядочиванию. Такой индекс подходит для короткой страницы.",
    "Укажи DESC для двух последних ключей.",
    "CREATE INDEX feed ON orders(client_id, day DESC, id DESC);",
    """keys=q('''SELECT a.attname, pg_index_column_has_property(i.indexrelid,n,'desc')
FROM pg_index i JOIN pg_class x ON x.oid=i.indexrelid
JOIN pg_am am ON am.oid=x.relam
CROSS JOIN LATERAL generate_series(1,i.indnkeyatts) AS k(n)
JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=i.indkey[n-1]
WHERE i.indrelid='public.orders'::regclass AND x.relname='feed'
AND am.amname='btree' AND i.indisvalid AND i.indpred IS NULL
AND i.indnkeyatts=3 ORDER BY n''').fetchall()
assert keys==[('client_id',False),('day',True),('id',True)], f'Проверь B-tree feed и направления сортировки. Ключи и флаги DESC: {keys}'""",
)
migration(
    "unique",
    "Единственная открытая корзина",
    "Создай в orders частичный уникальный индекс по client_id. Он должен запрещать два одновременных заказа new у одного клиента. Заказы других статусов не должны участвовать в проверке. Правило должно действовать при INSERT и UPDATE, в том числе из разных соединений.\nПример\nКлиент 8 может иметь три paid и один new. Второй new для него отклоняется. Для клиента 9 свой new допустим.",
    "Проверка SELECT перед INSERT допускает гонку конкурирующих запросов. Уникальность обеспечивает база.",
    "Создай уникальный индекс только для новых заказов.",
    "CREATE UNIQUE INDEX one_new ON orders(client_id) WHERE status='new';",
    """assert q('''SELECT EXISTS (
    SELECT FROM pg_index i JOIN pg_attribute a
      ON a.attrelid=i.indrelid AND a.attnum=i.indkey[0]
    WHERE i.indrelid='public.orders'::regclass AND i.indisunique AND i.indisvalid
    AND i.indnkeyatts=1 AND a.attname='client_id' AND i.indpred IS NOT NULL
)''').fetchone()[0], 'Проверь частичный уникальный индекс по client_id'
q("insert into orders values(20,1,2,'new',current_date),(21,1,5,'paid',current_date),(22,1,6,'paid',current_date)")
rejects("insert into orders values(23,1,5,'new',current_date)")
rejects("update orders set status='new' where id=21")
q("insert into orders values(25,4,5,'new',current_date)")
q("update orders set status='cancelled' where id=20")
q("insert into orders values(24,1,6,'new',current_date)")
q("insert into orders values(26,1,4,'cancelled',current_date),(27,1,2,'cancelled',current_date)")
rejects("update orders set client_id=1 where id=25")
rejects("update orders set status='new' where id=26")""",
)
migration(
    "view",
    "Контракт для отчёта",
    "Создай обычное представление paid_daily(day,revenue) с суммой paid по каждому дню оплат. Только дни с оплатой.\nПример\nДве оплаты 30 и 70 в один день дают одну строку с суммой 100. После перевода первой в cancelled представление должно показать 70.",
    "Обычное представление хранит запрос. Новая оплата отразится при следующем чтении.",
    "Сгруппируй по day после WHERE.",
    "CREATE VIEW paid_daily AS SELECT day,sum(amount) AS revenue FROM orders WHERE status='paid' GROUP BY day;",
    """assert q("select relkind from pg_class where oid=to_regclass('public.paid_daily')").fetchone()==('v',), 'Создай обычное представление paid_daily'
for change in (None, "update orders set status='paid' where id=2",
               "update orders set status='cancelled' where id in (1,3)",
               "insert into orders values(27,4,10,'paid','2026-03-01'),(28,4,10,'paid','2026-03-01')",
               "update orders set status='cancelled'"):
    if change:
        q(change)
    actual=q('select day,revenue from paid_daily order by day').fetchall()
    expected=q("select day,sum(amount) from orders where status='paid' group by day order by day").fetchall()
    assert actual==expected, f'После {change or "создания"} ожидалось {expected}, получено {actual}'""",
)

migration(
    "entry",
    "Таблица платежей",
    "Создай payments с тремя столбцами. Поле order_id типа int служит первичным ключом и ссылается на orders(id). Поля paid_at типа date и amount типа int обязательны. Ограничение CHECK должно отклонять amount <= 0. Существующие заказы и клиентов не меняй.\nПример\nПлатёж для заказа 1 на 100 допустим. Вторая запись с тем же order_id, неизвестный заказ и сумма 0 отклоняются базой.",
    "Проверь обязательность ссылки, уникальность и положительность суммы.",
    "PRIMARY KEY на order_id, REFERENCES orders(id), CHECK(amount>0).",
    """CREATE TABLE payments(
 order_id int PRIMARY KEY REFERENCES orders(id),
 paid_at date NOT NULL,
 amount int NOT NULL CHECK(amount>0)
);""",
    """structure('payments',{'order_id':'integer','paid_at':'date','amount':'integer'},['order_id'])
q("insert into payments(order_id,paid_at,amount) values(1,current_date,100),(2,current_date,50)")
assert q("select count(*) from payments").fetchone()==(2,)
for row in ('1,current_date,10','99,current_date,10','3,current_date,0','3,current_date,-5','3,null,10','3,current_date,null','null,current_date,10'):
    rejects('insert into payments(order_id,paid_at,amount) values ('+row+')')
rejects('update payments set amount=0 where order_id=1')
rejects('update payments set order_id=99 where order_id=2')""",
)
migration(
    "exam",
    "Возвраты по позициям",
    "Создай таблицу refunds с тремя полями order_id int NOT NULL со ссылкой на orders(id), sku int NOT NULL, amount int NOT NULL с CHECK amount > 0 и составным первичным ключом (order_id, sku). Существующие заказы и клиентов не меняй.\nПример\nВозвраты (1,10,5) и (1,11,3) допустимы. Повтор пары (1,10), нулевой amount и неизвестный заказ отклоняются.",
    "Составной ключ разрешает несколько возвратов разных SKU в одном заказе.",
    "PRIMARY KEY(order_id,sku) и REFERENCES orders(id).",
    """CREATE TABLE refunds(
 order_id int NOT NULL REFERENCES orders(id),
 sku int NOT NULL,
 amount int NOT NULL CHECK(amount>0),
 PRIMARY KEY(order_id,sku)
);""",
    """structure('refunds',{'order_id':'integer','sku':'integer','amount':'integer'},['order_id','sku'])
q("insert into refunds(order_id,sku,amount) values(1,10,5),(1,11,3),(2,10,1)")
for row in ('1,10,2','99,1,1','2,2,0','2,2,-1','2,2,null','null,2,1','2,null,1'):
    rejects('insert into refunds(order_id,sku,amount) values ('+row+')')
rejects('update refunds set sku=10 where order_id=1 and sku=11')
rejects('update refunds set amount=-1 where order_id=2')
rejects('update refunds set order_id=99 where order_id=2')""",
)
