"""PostgreSQL 15 labs. All SQL, backups and recovery run inside the task container."""
from .spec import module, modules, task, tasks, write
from .pg_demos import snapshot_setup


def lesson(n, title, goal, intro, parts, code, discussion, case, schema, setup=""):
    heading, story, sample, walk, question, right, wrong, why = intro
    position = n % 2
    init = write("workshop.sql",schema)+"\npsql -X -v ON_ERROR_STOP=1 -f workshop.sql\n"+setup
    module(n, "PostgreSQL", title, goal, "\n\n".join(p[1] for p in parts),
           (code, discussion[0]), discussion[1], discussion[2], env="pg", setup=init)
    modules[-1].update(
        pgLab=True, readingSections=parts, extra_schema=schema,
        intro=dict(title=heading,story=story,example=sample,walk=walk,prompt=question,
                   options=[wrong,right] if position else [right,wrong],correct=position,why=why),
        caseStudy=dict(title=case[0],prompt=case[1],explanation=case[2]))


def sql(key,title,goal,note,hint,answer,checks,starter="-- Напиши решение здесь.\n"):
    check = """python3 - <<'CHECK_PG'
from pathlib import Path
import psycopg
source=Path("answer.sql").read_text().strip()
assert any(line.strip() and not line.lstrip().startswith('--') for line in source.splitlines()), "Добавь SQL в answer.sql"
def connect(name):
    return psycopg.connect(autocommit=True,application_name=name,
        options="-c statement_timeout=4500 -c lock_timeout=1500")
with connect("grader") as db:
""" + checks + "\nCHECK_PG"
    task(key,title,goal,note,hint,answer,check,file="answer.sql",starter=starter)


feed = """CREATE TABLE shipment (
    id int PRIMARY KEY, hub int NOT NULL, created_at int NOT NULL,
    state text NOT NULL, amount int NOT NULL
);
INSERT INTO shipment
SELECT i, i%50, i/100, CASE WHEN i%11=0 THEN 'open' ELSE 'done' END, i%700+1
FROM generate_series(1,30000) i;
ANALYZE shipment;"""

lesson(134,"Как B-tree находит заказ",
    "Подбери порядок ключей для ленты отправлений и выясни, когда стоит уменьшить индекс.",
    ("Порядок составного ключа", "Индекс начинается с номера склада.", "(hub, created_at DESC, id DESC)", "Запросу нужны последние отправления сразу всех складов.",
     "Задаёт ли прямой проход по индексу единый порядок времени для всех складов?", "Нет", "Да", "Более новая запись второго склада может находиться после старых записей первого. Время упорядочено внутри складов."),
    [
    ("Устройство B-tree", "B-tree — сбалансированное дерево поиска. Внутренние страницы содержат границы диапазонов и ссылки на дочерние страницы. По значению hub сервер выбирает диапазон и спускается до листа. На листьях находятся упорядоченные ключи и ссылки на версии строк таблицы. Соседние листовые страницы связаны, поэтому после поиска начала диапазона можно читать следующие записи по порядку. В shipment 30 000 отправлений, из них 600 относятся к складу 7. Для выдачи первых пяти не обязательно сортировать все 600."),
    ("Расположение составного ключа", "В ключе (hub, created_at DESC, id DESC) сначала идут группы складов. Внутри группы отправления расположены от новых к старым, при равном времени первым идёт больший id. Условие hub = 7 позволяет перейти к началу нужной группы. Для ленты сразу всех складов тот же индекс не задаёт общий порядок времени. Обратный проход меняет направление сразу у всех сортируемых полей. Поэтому проверяй порядок каждого поля, по которому ещё нет равенства."),
    ("Ключ и полезная нагрузка", "В выдаче нужны id и amount. Номер уже есть в ключе. INCLUDE (amount) добавляет сумму в листовые записи индекса, сохраняя прежний порядок поиска. Это даёт планировщику возможность выбрать Index Only Scan. Видимость версии проверяется отдельно. Если для страницы нет отметки видимости для всех транзакций, придётся обратиться к таблице. Число таких обращений видно в Heap Fetches."),
    ("Цена индекса", "При добавлении строки сервер обслуживает подходящие индексы. Включение amount увеличивает их размер, а изменение суммы требует обновить и индексные данные. Если запрашивают только открытые отправления, частичный индекс с WHERE state = 'open' хранит лишь этот набор. При смене статуса меняется принадлежность строки индексу. Запрос по произвольному состоянию не может рассчитывать на полноту такого набора."),
    ("Сравнение двух планов", "Сначала выполни EXPLAIN из примера без нового индекса. Запиши узлы под Limit, фактическое число строк и обращения к буферам. Подготовь определение индекса в answer.sql, выполни файл и повтори тот же запрос. Проверь, исчезла ли отдельная сортировка и где остановилось чтение. Вторая попытка может быть быстрее из-за прогретой памяти. Сравнение только двух значений времени не отделяет этот эффект от изменения плана.",
     "$ psql -c 'EXPLAIN (ANALYZE, BUFFERS) SELECT id, amount FROM shipment WHERE hub=7 ORDER BY created_at DESC, id DESC LIMIT 5'\n$ psql -v ON_ERROR_STOP=1 -f answer.sql")
    ],
    "SELECT id, amount FROM shipment\nWHERE hub = 7\nORDER BY created_at DESC, id DESC\nLIMIT 5;",
    ("В учебной таблице created_at — целочисленная отметка времени. Два заказа одного склада могут получить одинаковую отметку.",
     "Нужен ли второй индекс для полностью обратного порядка внутри того же склада?",
     "B-tree можно читать назад. При фиксированном складе направления обоих оставшихся полей поменяются вместе."),
    ("После релиза лента замедлилась","Раньше выбирали один склад. Теперь нужен общий список по всем складам. Почему старый индекс потерял преимущество?",
     "Ключ начинается со склада. Внутри каждого склада записи упорядочены, но для общей ленты их придётся объединять или сортировать. Сравни планы с учётом реального объёма выдачи."), feed)

index_before = """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE shipment AS TABLE public.shipment")
    db.execute("ANALYZE shipment")
    db.execute(source)
    rows=db.execute('''
        SELECT i.indnkeyatts, i.indnatts, i.indoption::text,
          ARRAY(SELECT a.attname::text FROM unnest(i.indkey) WITH ORDINALITY AS k(num,pos)
            JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=k.num ORDER BY k.pos),
          pg_get_expr(i.indpred,i.indrelid),i.indisunique
        FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid JOIN pg_am am ON am.oid=c.relam
        WHERE i.indrelid='shipment'::regclass AND am.amname='btree' AND i.indisvalid
    ''').fetchall()
    assert len(rows)==1,"Создай один индекс B-tree на shipment без указания схемы"
    keys,total,flags,names,predicate,unique=rows[0]
    assert not unique,"Индекс не должен вводить новое ограничение уникальности"
    desc=[int(v)&1 for v in flags.split()]
"""

sql("feed","Лента склада",
    "Создай на shipment один неуникальный B-tree с ключами hub, created_at DESC, id DESC. Включи amount как дополнительное поле. Нужны все статусы. Имя произвольное, схему перед таблицей не указывай.\nПример\nУ склада 2 две записи с одной отметкой времени и id 8 и 12. При чтении в порядке ключа первой будет 12. Значение amount не определяет порядок.",
    "Платёж нужен только в выдаче. Он не должен участвовать в упорядочении.",
    "Поставь INCLUDE после закрывающей скобки списка ключей.",
    "CREATE INDEX by_hub ON shipment(hub, created_at DESC, id DESC) INCLUDE (amount);",
    index_before+"""    assert (keys,total,names)==(3,4,['hub','created_at','id','amount']),"Проверь порядок ключей и INCLUDE"
    assert desc==[0,1,1] and predicate is None,"Нужны два DESC и все статусы"
    db.execute("ROLLBACK")""")

sql("partial","Только открытые отправления",
    "Создай один неуникальный B-tree на shipment по hub, затем id по возрастанию. Оставь только строки со state = 'open'. Никаких дополнительных полей. Используй простое равенство с колонкой слева, без имени схемы.\nПример\nСтрока склада 3 с id 5 и state=open входит в индекс. После смены статуса на done она перестаёт удовлетворять условию индекса.",
    "Частичный индекс не изменяет данные в таблице.",
    "Условие WHERE относится к CREATE INDEX и идёт после списка ключей.",
    "CREATE INDEX pending ON shipment(hub,id) WHERE state='open';",
    index_before+"""    assert (keys,total,names,desc)==(2,2,['hub','id'],[0,0]),"Ожидались два ключа по возрастанию"
    assert predicate=="(state = 'open'::text)","Проверь условие частичного индекса"
    db.execute("ROLLBACK")""")


def sql_variant(phase, title, goal, answer, checks):
    """Reuse the PostgreSQL sandbox without publishing a practice answer."""
    sql(phase, title, goal, "Работай в answer.sql.", "Сверь результат с условием.", answer, checks)


sql_variant("entry", "Выгрузка за день",
    "Отправления с одним created_at выгружают по возрастанию hub, внутри склада по убыванию id. Создай один неуникальный B-tree на shipment. Первым ключом сделай created_at по возрастанию, затем два ключа в порядке выдачи. Все строки, без INCLUDE. Не указывай схему таблицы.",
    "CREATE INDEX day_export ON shipment(created_at, hub, id DESC);",
    index_before+"""    assert (keys,total,names,desc)==(3,3,['created_at','hub','id'],[0,0,1]),"Проверь ключи и порядок выдачи"
    assert predicate is None,"Выгружаются все статусы"
    db.execute("ROLLBACK")""")
sql_variant("exam", "Крупные завершённые отправления",
    "Для одного hub ищут самые дорогие отправления со state = 'done'. При равной сумме меньший id идёт первым. Создай на shipment один частичный неуникальный B-tree. Начни с hub ASC, дальше задай прямой порядок выдачи. Включи created_at только как полезную нагрузку. Используй простое равенство с колонкой слева, без имени схемы.",
    "CREATE INDEX completed ON shipment(hub,amount DESC,id) INCLUDE(created_at) WHERE state='done';",
    index_before+"""    assert (keys,total,names,desc)==(3,4,['hub','amount','id','created_at'],[0,1,0]),"Сверь порядок, направления и покрытие"
    assert predicate=="(state = 'done'::text)","Проверь условие отбора завершённых"
    db.execute("ROLLBACK")""")


lesson(135,"Как читать EXPLAIN ANALYZE",
    "Сопоставь оценку с фактическим числом строк и найди причину лишней работы.",
    ("Раннее завершение", "Сервер читает индекс по порядку выдачи.", "Limit · actual rows=5\nIndex Scan · actual rows=5 loops=1", "Отдельной сортировки нет.",
     "Доказано ли, что условию соответствуют только пять строк?", "Нет", "Да", "Limit перестал запрашивать строки. В индексе могут оставаться другие совпадения."),
    [
    ("Оценка и измерение", "Планировщик выбирает способ получить результат по оценкам стоимости. В cost=0.00..650.00 первое число относится к началу выдачи, второе — к полной обработке. Единицы условны. Поле rows показывает предполагаемое число строк на выходе узла. EXPLAIN ANALYZE исполняет оператор и добавляет фактические показатели. Для UPDATE это реальное изменение данных. Самостоятельная команда ANALYZE собирает статистику для планировщика."),
    ("Поток строк", "Читай дерево от источников к результату. Seq Scan читает таблицу, Filter отбрасывает неподходящие строки, Sort упорядочивает, Limit ограничивает выдачу. При этом запрос на следующую строку идёт от родителя к дочернему узлу. Limit может остановить упорядоченный Index Scan после пяти строк. Сортировке даже для первых пяти обычно нужно увидеть все подходящие строки, чтобы исключить более выгодного кандидата в конце."),
    ("Повторные выполнения", "Запись actual rows=3 loops=100 означает в среднем три выданные строки на запуск, всего примерно 300. Это характерно для внутренней стороны Nested Loop, которую вызывают для разных строк внешней стороны. Значения времени выполнения узла также усредняются по циклам. Время родителя уже включает работу дочерних узлов. Сумма всех времён дерева завышает длительность запроса."),
    ("Изменение распределения", "Если раньше каждый склад давал 2% строк, а после загрузки склад 7 даёт половину, старая оценка сильно занижает объём чтения. Найди первый узел с заметным расхождением между rows и actual rows. Обнови статистику через ANALYZE shipment (hub) и сравни оценки. При большой доле совпадений последовательный просмотр может стать выгоднее множества обращений по индексу. Само появление Seq Scan ещё не указывает на проблему."),
    ("Буферы и формат JSON", "Shared Hit означает, что блок уже находился в общих буферах PostgreSQL. Shared Read означает загрузку блока в буферы. Запрос могла обслужить память операционной системы, поэтому это не точный счётчик физических чтений с устройства. Счётчики буферов родителя включают дочерние узлы. Для автоматического разбора используй EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) перед исходным SELECT и сохрани условия запроса без изменений.",
     "$ psql -c 'EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM shipment WHERE hub=7'"),
    ],
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)\nSELECT amount FROM shipment WHERE hub=4 AND state='open';",
    ("Результат — массив с одним объектом. Поле Plan содержит корневой узел. Найди Plan Rows, Actual Rows и Actual Loops. При одном проходе Actual Rows соответствует числу выбранных отправлений. Для сравнения вернись к обычному SELECT count(*) с этим же фильтром.",
     "Обязательно ли Seq Scan означает проблему?", "Нет. Для маленькой таблицы или большой доли строк один последовательный проход может оказаться дешевле множества обращений по индексу."),
    ("Запрос стал медленнее в десять раз","На тестовой базе он выбирал 1% строк, а после импорта почти половину. Нужно ли сразу запретить последовательное чтение?",
     "Сначала сравни Plan Rows и Actual Rows и проверь актуальность статистики. При изменении распределения оптимальный способ чтения тоже может измениться."),feed)

sql("plan","Сними фактический план",
    "В answer.sql добавь к готовому запросу SELECT id FROM shipment WHERE hub=7 план с фактическим выполнением, статистикой буферов и выводом JSON. Сохрани сам SELECT. Не указывай имя схемы. Проверка повторит измерение с дополнительными строками. Тип сканирования не фиксирован.\nПример\nЕсли отобрано 18 строк, в корневом Plan ожидается Actual Rows со значением 18. Число зависит от данных. Верни план исходной выборки, а не число 18.",
    "Стоимость и длительность запроса не сравниваются с фиксированным значением.",
    "Укажи ANALYZE, BUFFERS и FORMAT JSON в скобках перед SELECT.",
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM shipment WHERE hub=7;",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE shipment AS TABLE public.shipment")
    for num,hub in enumerate([7,9,7],40001):
        db.execute("INSERT INTO shipment VALUES(%s,%s,0,'open',10)",(num,hub))
        expected=db.execute("SELECT count(*) FROM shipment WHERE hub=7").fetchone()[0]
        output=db.execute(source).fetchone()
        assert output and isinstance(output[0],list),"Нужен FORMAT JSON"
        plan=output[0][0]["Plan"]
        assert plan.get("Actual Rows")==expected,"Проверь ANALYZE и фильтр по складу"
        assert "Local Hit Blocks" in plan and plan["Local Hit Blocks"]+plan["Local Read Blocks"]>0,"Добавь BUFFERS и прочитай shipment"
    db.execute("ROLLBACK")""",starter="-- Добавь параметры плана выше запроса\nSELECT id FROM shipment WHERE hub=7;\n")

sql("stats","После массовой загрузки",
    "Обнови статистику распределения shipment.hub командой ANALYZE. При проверке в отдельную таблицу shipment загрузят много строк с одним новым складом. Схему не указывай. Данные менять нельзя.\nПример\nПосле загрузки у нового склада много отправлений. Данные и число строк должны остаться прежними. Меняются сведения для планировщика.",
    "ANALYZE таблицы и EXPLAIN ANALYZE запроса решают разные задачи.",
    "После имени таблицы можно в скобках перечислить нужные столбцы.",
    "ANALYZE shipment (hub);",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE shipment AS TABLE public.shipment")
    db.execute("INSERT INTO shipment SELECT i,77,0,'open',1 FROM generate_series(1,60000) i")
    db.execute(source)
    row=db.execute("SELECT most_common_vals::text FROM pg_stats WHERE schemaname=(SELECT nspname FROM pg_namespace WHERE oid=pg_my_temp_schema()) AND tablename='shipment' AND attname='hub'").fetchone()
    assert row and row[0] and row[0].strip('{}').split(',')[0]=='77',"В статистике hub пока не видно преобладающего склада"
    assert db.execute("SELECT count(*) FROM shipment").fetchone()==(90000,),"Сохрани строки"
    db.execute("ROLLBACK")""")

def measure_filter(condition):
    # A small TEMP table isolates the observation from changes made in the shell.
    return f"""    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE shipment (LIKE public.shipment)")
    for i,(hub,state,amount) in enumerate([(4,'open',99),(4,'done',100),(7,'open',100),
            (4,'open',100),(4,'open',101),(8,'done',101),(4,'done',0),(7,'open',90)],1):
        db.execute("INSERT INTO shipment VALUES(%s,%s,0,%s,%s)",(i,hub,state,amount))
        expected=db.execute("SELECT count(*) FROM shipment WHERE {condition}").fetchone()[0]
        row=db.execute(source).fetchone()
        assert row and isinstance(row[0],list) and row[0],"Ожидался JSON-план"
        plan=row[0][0]["Plan"]
        assert plan.get("Actual Rows")==expected,"Сверь фильтр и фактическое число строк"
        assert plan.get("Actual Loops")==1 and plan.get("Local Hit Blocks",0)+plan.get("Local Read Blocks",0)>0,"Нужен фактический план с буферами временной таблицы"
    db.execute("ROLLBACK")"""


sql_variant("entry", "Диагностика смены",
    "В answer.sql получи фактический план с буферами в формате JSON для выборки id из shipment. Нужны все открытые отправления (state = 'open') склада hub = 4. Без ограничения числа строк и имени схемы.",
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM shipment WHERE hub=4 AND state='open';",
    measure_filter("hub=4 AND state='open'"))
sql_variant("exam", "Две категории проверки",
    "В answer.sql выведи фактический план с буферами в JSON для выборки id из shipment. Включи все завершённые отправления (state = 'done') склада 4 и открытые (state = 'open') любого склада с amount не меньше 100. Без LIMIT и имени схемы.",
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM shipment WHERE (hub=4 AND state='done') OR (state='open' AND amount>=100);",
    measure_filter("(hub=4 AND state='done') OR (state='open' AND amount>=100)"))


inventory = """CREATE TABLE shelf(id int PRIMARY KEY, qty int NOT NULL CHECK(qty>=0));
INSERT INTO shelf VALUES(1,5),(2,8);"""

observe = """import psycopg
with psycopg.connect(autocommit=True) as a, psycopg.connect(autocommit=True) as b:
    q = 'SELECT qty, xmin::text, ctid::text FROM shelf WHERE id=1'
    a.execute('BEGIN ISOLATION LEVEL REPEATABLE READ')
    print('Отчёт до поставки', a.execute(q).fetchone())
    b.execute('UPDATE shelf SET qty=qty+1 WHERE id=1')
    print('Касса после поставки', b.execute(q).fetchone())
    b.execute('VACUUM shelf')
    print('Отчёт после VACUUM', a.execute(q).fetchone())
    a.execute('COMMIT')
    print('Новый отчёт', a.execute(q).fetchone())"""

lesson(136,"Почему VACUUM не удалил старую версию",
    "Посмотри на версии одной строки из двух сессий и проверь, что изменилось после обслуживания таблицы.",
    ("Видимость версии", "Отчёт получил снимок до изменения остатка.", "А · читает 12 в Repeatable Read\nБ · сохраняет 10 и выполняет VACUUM\nА · читает повторно", "Сессия А не меняла данные и не завершала транзакцию.",
     "Какое значение увидит отчёт?", "12", "10", "Прежняя версия нужна активному снимку. VACUUM не может удалить её из-за одной лишь фиксации нового значения."),
    [
    ("Логическая строка и её версии", "При UPDATE PostgreSQL обычно создаёт новую физическую версию строки. Идентификатор товара id при этом сохраняется. Системное поле xmin указывает транзакцию, создавшую версию, а ctid содержит номер блока и позицию внутри него. Два чтения одного id могут показать разные ctid. Для долговременной ссылки нужен логический ключ. Физический адрес может измениться при обновлении или переписывании таблицы."),
    ("Видимость изменений", "MVCC позволяет каждому запросу видеть согласованный набор версий. После фиксации поставки новый читатель видит увеличенный остаток. Отчёт в Repeatable Read, который получил снимок до поставки, продолжает видеть прежнюю версию. Фиксация транзакции поставщика меняет видимость для новых снимков, но не делает старую версию немедленно ненужной."),
    ("Работа VACUUM", "Обычный VACUUM освобождает для повторного использования место от версий, которые уже не могут потребоваться читателям. Пока старый снимок допускает чтение прежней версии, удалить её нельзя. После завершения отчёта появляется возможность очистки при следующем проходе. Размер файла обычно не уменьшается. VACUUM FULL переписывает таблицу и требует более сильной блокировки. В лаборатории требуется обычная очистка."),
    ("Карта видимости", "Для страницы, где все строки видимы всем транзакциям, PostgreSQL может установить отметку all-visible. Тогда Index Only Scan не обязан проверять каждую версию в таблице. Изменения могут сбросить отметку, а VACUUM снова установить её при подходящих условиях. В VACUUM (ANALYZE) дополнительно обновляется статистика. Выполняй эту команду вне блока BEGIN и COMMIT."),
    ("Чтение опыта с двумя сессиями", "Запусти versions.py и сопоставь четыре наблюдения. В первом отчёте запиши qty, xmin и ctid. Сравни их с повторным чтением в той же транзакции после поставки и VACUUM. Они должны совпасть. Затем сравни результат поставщика и новый отчёт после завершения старой транзакции. Это вторая пара совпадений. При повторном запуске остаток увеличивается, а номера транзакций меняются. Для сравнения в задании приведи xmin и ctid к text.",
     "$ python3 versions.py")
    ],
    "SELECT id, qty, xmin, ctid\nFROM shelf ORDER BY id;",
    ("В записи ctid вида (0,2) первое число обозначает блок, второе — позицию внутри него. Служебные поля имеют собственные типы. Когда задан текстовый контракт, приведи каждое поле к text. Например, SELECT ctid::text FROM shelf выводит положение версии как строку.",
     "Можно ли сортировать события приложения по xmin?", "Нет. Номера транзакций не задают порядок фиксации, а пространство обычных идентификаторов циклическое."),
    ("Таблица не худеет","После VACUUM размер файла прежний. Означает ли это, что обслуживание не сработало?",
     "Проверь, появились ли страницы, пригодные для повторного использования, и нет ли старых снимков. Сравни скорость роста при следующих записях. Один размер файла не отвечает на эти вопросы."),
    inventory,write("versions.py",observe)+"\n"+snapshot_setup)

sql("versions","Две версии одной полки",
    "В одном SELECT верни для id=1 четыре поля в порядке id, qty, xmin в виде text и ctid в виде text. Проверка прочитает ответ до и после обновления из другой сессии.\nПример\nФорма результата — (1, 5, \"742\", \"(0,1)\"). Последние два значения условные. Получи их из текущей версии строки.",
    "Не подставляй числа из примера. Проверка сама создаёт новые версии.",
    "Системные столбцы доступны по имени. Преобразование записывается как выражение::text.",
    "SELECT id, qty, xmin::text, ctid::text FROM shelf WHERE id=1;",
    """    with connect("report") as reader:
        reader.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
        ref="SELECT id,qty,xmin::text,ctid::text FROM shelf WHERE id=1"
        first=reader.execute(ref).fetchall()
        db.execute("UPDATE shelf SET qty=qty+1 WHERE id=1")
        current=db.execute(ref).fetchall()
        assert reader.execute(source).fetchall()==first,"Отчёт должен видеть старую версию"
        assert db.execute(source).fetchall()==current and first!=current,"Проверь типы и порядок столбцов"
        reader.execute("COMMIT")
        assert reader.execute(source).fetchall()==current,"Новый снимок должен видеть поставку" """)

sql("vacuum","Подготовить таблицу к чтению",
    "Одной командой выполни обычный VACUUM со сбором статистики по shelf. Не переписывай таблицу через FULL. Проверка использует собственную временную shelf и сравнивает её физический файл, данные, карту видимости и статистику.\nПример\nДо операции у полки 1 остаток 5. После операции всё ещё 5. Физический файл таблицы остаётся прежним.",
    "VACUUM нельзя выполнять в блоке BEGIN. Здесь команда запускается отдельно.",
    "Параметр ANALYZE помещается в круглые скобки сразу после VACUUM.",
    "VACUUM (ANALYZE) shelf;",
    """    db.execute("CREATE TEMP TABLE shelf AS SELECT i id,i%10 qty FROM generate_series(1,5000) i")
    old=db.execute("SELECT pg_relation_filenode('shelf')").fetchone()
    db.execute(source)
    assert db.execute("SELECT pg_relation_filenode('shelf')").fetchone()==old,"Нужна очистка без переписывания"
    assert db.execute("SELECT relallvisible>0 FROM pg_class WHERE oid='shelf'::regclass").fetchone()==(True,),"Ожидались страницы all-visible"
    assert db.execute("SELECT count(*) FROM pg_stats WHERE schemaname=(SELECT nspname FROM pg_namespace WHERE oid=pg_my_temp_schema()) AND tablename='shelf'").fetchone()==(2,),"Не забудь ANALYZE"
    assert db.execute("SELECT count(*),sum(qty) FROM shelf").fetchone()==(5000,22500),"Не меняй остатки" """)


sql_variant("entry","Снимок всего склада",
    "Одним SELECT из shelf верни id, qty и xmin в виде text для полок с положительным остатком. Порядок по id. Запрос будет выполнен до и после изменения на двух соединениях.",
    "SELECT id,qty,xmin::text FROM shelf WHERE qty>0 ORDER BY id;",
    """    db.execute('UPDATE shelf SET qty=CASE id WHEN 1 THEN 0 ELSE 8 END')
    ref="SELECT id,qty,xmin::text FROM shelf WHERE qty>0 ORDER BY id"
    with connect("audit") as reader:
        reader.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
        snapshot=reader.execute(ref).fetchall()
        assert reader.execute(source).fetchall()==snapshot, "Проверь фильтр и тип xmin"
        db.execute("UPDATE shelf SET qty=qty+2")
        db.execute("VACUUM shelf")
        assert reader.execute(source).fetchall()==snapshot, "Старый снимок изменился"
        reader.execute("COMMIT")
        assert reader.execute(source).fetchall()==db.execute(ref).fetchall(), "Проверь новые версии строк" """)

sql_variant("exam","Отчёт, который удерживает снимок",
    "Из pg_stat_activity верни pid и application_name простаивающих в транзакции подключений к текущей базе с непустым backend_xmin. Учитывай только имена с префиксом report- и состояние idle in transaction. Порядок по pid. Состав открытых транзакций изменится между проверками.",
    """SELECT pid,application_name FROM pg_stat_activity
WHERE datname=current_database() AND application_name LIKE 'report-%'
  AND state='idle in transaction' AND backend_xmin IS NOT NULL ORDER BY pid;""",
    """    with connect('report-x') as x, connect('report-y') as y, connect('other') as other, connect('report-free') as free:
        for c in (x,y,other):
            c.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
            c.execute("SELECT * FROM shelf")
        free.execute("BEGIN ISOLATION LEVEL READ COMMITTED")
        free.execute("SELECT * FROM shelf")
        for active in ((x,y),(y,),()):
            want=sorted((c.info.backend_pid,"report-x" if c is x else "report-y") for c in active)
            assert db.execute(source).fetchall()==want,"Проверь границу снимка, состояние сессии и фильтр отчётов"
            if active: active[0].execute("ROLLBACK")""")


# A blocked UPDATE runs on its own connection. Poll for the actual wait edge.
waiter = """import time
from concurrent.futures import ThreadPoolExecutor
with connect('warehouse') as holder, connect('checkout') as client, ThreadPoolExecutor(1) as pool:
    holder.execute("BEGIN")
    holder.execute("SELECT id FROM shelf WHERE id=1 FOR UPDATE")
    client.execute("BEGIN")
    client.execute("SET LOCAL lock_timeout='6s'")
    client.execute("SET LOCAL statement_timeout='7s'")
    try:
        pair=(client.info.backend_pid,holder.info.backend_pid)
        job=pool.submit(client.execute,'UPDATE shelf SET qty=qty+1 WHERE id=1')
        deadline=time.monotonic()+3
        while not db.execute("SELECT %s=ANY(pg_blocking_pids(%s))",pair[::-1]).fetchone()[0]:
            if job.done(): job.result()
            if time.monotonic()>deadline: raise RuntimeError("Не удалось воспроизвести ожидание")
            time.sleep(.02)
        found=db.execute(source).fetchall()
        assert found==[pair],f"Нужна пара ожидающий → блокирующий, получено {found}"
    finally:
        holder.execute("ROLLBACK")
        job.result(timeout=3)
        client.execute("ROLLBACK")
"""
locking_demo = """import psycopg
from concurrent.futures import ThreadPoolExecutor
with psycopg.connect(autocommit=True) as a, psycopg.connect(autocommit=True) as b, ThreadPoolExecutor(1) as pool:
    a.execute('BEGIN')
    a.execute('SELECT id FROM shelf WHERE id=1 FOR UPDATE')
    b.execute('BEGIN')
    b.execute("SET LOCAL lock_timeout='5s'")
    try:
        pid=b.info.backend_pid
        f=pool.submit(b.execute,'UPDATE shelf SET qty=qty+1 WHERE id=1')
        import time
        for _ in range(100):
            ids=a.execute('SELECT pg_blocking_pids(%s)',(pid,)).fetchone()[0]
            if ids: break
            time.sleep(.02)
        print('Ожидает',pid,'Блокируют',ids)
    finally:
        a.execute('ROLLBACK')
    f.result()
    print('После завершения A',a.execute('SELECT pg_blocking_pids(%s)',(pid,)).fetchone()[0])
    b.execute('ROLLBACK')"""

lesson(137,"Кто удерживает блокировку",
    "Построй цепочку ожидания и выбери, когда запрос должен сразу вернуть управление.",
    ("Смысл пустого результата", "Обе подходящие строки уже заблокированы другими работниками.", "SELECT … FOR UPDATE SKIP LOCKED", "Работник получил ноль строк.",
     "Доказывает ли это, что очередь пуста?", "Нет", "Да", "Запрос не нашёл доступной работы. Занятые строки были пропущены."),
    [
    ("Чтение и конкурирующая запись", "Пока транзакция меняет строку, другая сессия при обычном SELECT может прочитать предыдущую зафиксированную версию. UPDATE той же строки должен дождаться исхода первой транзакции. Если первая отменит изменение, доступной останется прежняя версия. При Read Committed после фиксации первой транзакции вторая проверит своё условие на новой версии. Ожидание связано с конфликтом операций, а не с размером таблицы."),
    ("Направление ожидания", "В pg_stat_activity одна строка соответствует серверному процессу. Имя приложения помогает найти подключение checkout. Для его pid функция pg_blocking_pids возвращает массив процессов, мешающих продолжить работу. Функция unnest разворачивает его в строки. В каждой паре сначала указывай ожидающий процесс, затем блокирующий. Пустой массив означает отсутствие таких зависимостей в момент наблюдения."),
    ("Политика очереди", "Обычный FOR UPDATE ждёт блокировку. NOWAIT немедленно возвращает ошибку, если требуемая строка уже занята. SKIP LOCKED исключает занятые строки из выдачи. Для оформления конкретного заказа важно различать отказ из-за занятости и отсутствие заказа. Для очереди независимых работ пропуск допустим. После ошибки внутри транзакции нужен откат всей операции либо возврат к заранее установленной точке сохранения."),
    ("Взаимная блокировка", "Если А удерживает строку 1 и ждёт 2, а Б удерживает 2 и ждёт 1, ожидание образует цикл. PostgreSQL обнаруживает взаимную блокировку и прерывает одну транзакцию с SQLSTATE 40P01. Другая может продолжить работу. Единый порядок захвата строк снижает риск. Сетевой вызов во время удержания блокировки продлевает ожидание для других запросов."),
    ("Наблюдение на стенде", "Скрипт locks.py удерживает строку, запускает вторую сессию и выводит зависимости до освобождения и после. Если выполнить запрос вручную уже после завершения скрипта, массив будет пуст. Для проверки создаётся новый конфликт с другими pid. Выбирай checkout по имени подключения, затем вычисляй блокирующие процессы во время выполнения запроса.",
     "$ python3 locks.py")
    ],
    "SELECT pid, application_name, state,\n       pg_blocking_pids(pid) AS blockers\nFROM pg_stat_activity\nWHERE datname = current_database();",
    ("Пустой массив означает, что функция сейчас не видит блокирующих процессов. Сессия всё равно может ждать сеть или диск.",
     "Почему опасно завершать любую долгую сессию?", "Она может быть жертвой ожидания. Начни с цепочки, возраста транзакции и владельца операции."),
    ("Минута на оплату","Приложение обращается к платёжной системе, пока удерживает блокировку строки. Что изменить?",
     "Сократи транзакцию до локальных изменений. Зафиксируй промежуточное состояние заказа, а сетевую операцию свяжи с ним через устойчивый идентификатор. Продумай повтор и отмену."), inventory,write("locks.py",locking_demo))

sql("blockers","Найди пару процессов",
    "Найди ожидающие подключения с application_name равным checkout. Для каждой связи верни два целых числа — PID ожидающего подключения, затем PID блокирующего процесса. По одной строке на пару. Проверка создаёт конфликт на shelf только на время выполнения запроса.\nПример\nСессия 801 ждёт 702. Верни (801, 702). Используй фактические номера подключений, они меняются при каждом запуске.",
    "Не перепутай направление зависимости. Ожидающий известен по application_name.",
    "Используй unnest(pg_blocking_pids(pid)) в списке SELECT для строк pg_stat_activity.",
    "SELECT pid, unnest(pg_blocking_pids(pid)) FROM pg_stat_activity WHERE application_name='checkout';",
    "\n".join("    "+line for line in waiter.splitlines()))

sql("nowait","Не оставляй кассу ждать",
    "Верни id и qty полки 1 и заблокируй её FOR UPDATE. Если она занята, немедленно верни ошибку NOWAIT. Данные не меняй. Запрос выполняется внутри транзакции.\nПример\nСвободная полка 1 с запасом 5 → (1, 5). При конфликте нужна ошибка 55P03, а не пустой набор и не ожидание таймаута.",
    "Пустой набор и ошибка имеют разный смысл для вызывающего кода.",
    "NOWAIT идёт после FOR UPDATE. Проверка отличает конфликт от тайм-аута.",
    "SELECT id, qty FROM shelf WHERE id=1 FOR UPDATE NOWAIT;",
    """    with connect("holder") as other:
        other.execute("BEGIN")
        other.execute("SELECT * FROM shelf WHERE id=1 FOR UPDATE")
        db.execute("BEGIN")
        db.execute("SET LOCAL lock_timeout=0")
        db.execute("SET LOCAL statement_timeout='800ms'")
        try: db.execute(source)
        except psycopg.errors.LockNotAvailable: pass
        except psycopg.errors.QueryCanceled: raise AssertionError("Запрос ждал. Добавь NOWAIT")
        else: raise AssertionError("Ожидалась ошибка блокировки")
        db.execute("ROLLBACK")
        other.execute("ROLLBACK")
        before=db.execute("SELECT id,qty FROM shelf WHERE id=1").fetchall()
        db.execute("BEGIN")
        assert db.execute(source).fetchall()==before,"Верни id, qty"
        other.execute("BEGIN")
        other.execute("SELECT * FROM shelf WHERE id=2 FOR UPDATE NOWAIT")
        try: other.execute("SELECT * FROM shelf WHERE id=1 FOR KEY SHARE NOWAIT")
        except psycopg.errors.LockNotAvailable: pass
        else: raise AssertionError("Первая полка должна оставаться заблокированной FOR UPDATE")
        other.execute("ROLLBACK")
        db.execute("ROLLBACK")""")

sql_variant("entry","Крупнейшая свободная партия",
    "В одном SELECT верни id и qty одной незаблокированной полки с максимальным положительным остатком. При равенстве нужен меньший id. Удерживай выбранную строку для обновления до конца открытой транзакции. Не меняй данные. Если выбора нет, верни пустой результат.",
    "SELECT id,qty FROM shelf WHERE qty>0 ORDER BY qty DESC,id LIMIT 1 FOR UPDATE SKIP LOCKED;",
    """    with connect('loader') as other:
        for a,b,held in [(4,9,1),(7,7,0),(0,5,2),(4,9,2),(5,8,0)]:
            db.execute("UPDATE shelf SET qty=CASE id WHEN 1 THEN %s ELSE %s END",(a,b))
            other.execute("BEGIN")
            other.execute("SELECT * FROM shelf WHERE id=%s FOR UPDATE",(held,))
            db.execute("BEGIN")
            rows=[(1,a),(2,b)]
            want=sorted((r for r in rows if r[0]!=held and r[1]>0),key=lambda r:(-r[1],r[0]))[:1]
            assert db.execute(source).fetchall()==want,"Проверь порядок и пропуск занятых строк"
            assert db.execute("TABLE shelf ORDER BY id").fetchall()==rows,"Не меняй остатки"
            visible=other.execute("SELECT id,qty FROM shelf ORDER BY id FOR UPDATE SKIP LOCKED").fetchall()
            assert visible==[r for r in rows if r not in want],"Заблокируй только выбранную полку"
            other.execute("ROLLBACK")
            db.execute("ROLLBACK")""")

sql_variant("exam","Кто задержал две кассы",
    "Верни для каждого подключения с именем sale-… в текущей базе, ожидающего блокировку, его application_name, PID блокирующего процесса и application_name этого процесса. Одна строка на пару, сортировка по имени кассы, затем по PID блокирующего. Свободные кассы пропусти.",
    """SELECT w.application_name,b.pid,b.application_name
FROM pg_stat_activity w JOIN pg_stat_activity b ON b.pid=ANY(pg_blocking_pids(w.pid))
WHERE w.datname=current_database() AND w.application_name LIKE 'sale-%'
ORDER BY w.application_name,b.pid;""",
    """    import time
    from concurrent.futures import ThreadPoolExecutor
    with connect('pack') as p, connect('return') as r, connect('sale-a') as a, connect('sale-b') as b, connect('sale-c') as idle, ThreadPoolExecutor(2) as pool:
        jobs=[]
        for i,holder in enumerate([p,r],1):
            holder.execute("BEGIN")
            holder.execute("SELECT id FROM shelf WHERE id=%s FOR UPDATE",(i,))
        try:
            for i,c in enumerate([b,a],1):
                c.execute("BEGIN")
                c.execute("SET LOCAL statement_timeout='7s'")
                c.execute("SET LOCAL lock_timeout='6s'")
                jobs.append(pool.submit(c.execute,"UPDATE shelf SET qty=qty+1 WHERE id=%s",(i,)))
            want=[('sale-a',r.info.backend_pid,'return'),('sale-b',p.info.backend_pid,'pack')]
            deadline=time.monotonic()+3
            while not all(db.execute("SELECT %s=ANY(pg_blocking_pids(%s))",(h.info.backend_pid,c.info.backend_pid)).fetchone()[0] for h,c in [(p,b),(r,a)]):
                if time.monotonic()>deadline: raise AssertionError("Ожидание не установлено")
                time.sleep(.02)
            assert db.execute(source).fetchall()==want,"Сверь обе пары ожидания"
            p.execute("ROLLBACK")
            jobs[0].result(timeout=2)
            assert db.execute(source).fetchall()==want[:1],"Одна касса уже продолжила работу"
        finally:
            for holder in (p,r):
                if holder.info.transaction_status: holder.execute("ROLLBACK")
            for job in jobs: job.result(timeout=2)
            for c in (a,b): c.execute("ROLLBACK")""")


checkout = """CREATE TABLE receipt(id int PRIMARY KEY, total int NOT NULL CHECK(total>0));
CREATE TABLE tag(receipt_id int REFERENCES receipt, label text NOT NULL,
    PRIMARY KEY(receipt_id,label));
INSERT INTO receipt VALUES(1,500);
INSERT INTO tag VALUES(1,'paid');"""

lesson(138,"Границы транзакции и точки сохранения",
    "Сохрани обязательные изменения вместе и отмени только необязательный шаг после ошибки.",
    ("Граница фиксации", "Чек был создан после начала транзакции.", "BEGIN → чек → SAVEPOINT s → метка\nROLLBACK TO s → RELEASE s → ROLLBACK", "Последний откат относится ко всей транзакции.",
     "Останется ли новый чек?", "Нет", "Да", "RELEASE только снимает точку. До COMMIT изменения чека можно отменить полным откатом."),
    [
    ("Граница транзакции", "Чек и обязательные позиции должны сохраняться вместе. Если подтверждать каждую команду отдельно, сбой между ними оставит неполную продажу. BEGIN связывает команды в транзакцию, COMMIT фиксирует её изменения, ROLLBACK отбрасывает их. Необязательная метка может иметь отдельное правило обработки ошибок. Оно должно быть задано явно, иначе частичное продолжение операции окажется случайным."),
    ("Частичный откат", "SAVEPOINT задаёт именованную точку внутри открытой транзакции. ROLLBACK TO отменяет последующие изменения и оставляет саму точку доступной. RELEASE убирает точку, сохраняя текущие изменения в составе внешней транзакции. Никакая из этих команд не делает чек видимым другим сессиям до COMMIT. Полный откат по-прежнему отменит и чек."),
    ("Первая ошибка", "Код 23505 означает нарушение уникальности. После такой ошибки транзакция не примет обычный SELECT и вернёт 25P02. Это следствие предыдущей ошибки. Если до необязательного шага был установлен SAVEPOINT, сначала вернись к нему и только потом выполняй дальнейшие запросы. Отсутствующую точку после ошибки создать уже нельзя. Если ошибка затрагивает обязательный шаг, откати всю операцию."),
    ("Одно соединение в Go", "Начни операцию через BeginTx и выполняй связанные запросы через полученный sql.Tx. Вызов db.ExecContext вместо tx.ExecContext может использовать другое соединение. Его изменения не подчиняются откату текущей транзакции. Предусмотри Rollback при раннем выходе и отдельно обработай ошибку Commit. При разрыве связи во время фиксации уточни результат по устойчивому идентификатору операции до повторного списания."),
    ("Состояние до и после отката", "В psql выполни пример до RELEASE включительно. Сравни SELECT * FROM receipt и SELECT * FROM tag. Чек 9 виден в этой сессии, рекламной метки нет. Затем выполни заключительный ROLLBACK и сравни таблицы ещё раз. В заданиях внешняя транзакция уже открыта проверкой. В answer.sql не переноси BEGIN и завершение внешней транзакции.",
     "$ psql")
    ],
    "BEGIN;\nINSERT INTO receipt VALUES (9, 300);\nSAVEPOINT extra;\nINSERT INTO tag VALUES (9, 'promo');\nROLLBACK TO extra;\nRELEASE extra;\nROLLBACK;",
    ("До последней строки внутри своей сессии ты увидишь чек 9 без promo. После полного отката исчезнет и он. Если бы внешняя транзакция завершилась через COMMIT, чек сохранился бы без метки.",
     "Может ли ROLLBACK отменить уже отправленное письмо?", "Нет. Для внешнего действия можно сохранить намерение в той же транзакции и поручить отправку отдельному обработчику."),
    ("После конфликта посыпались ошибки","В журнале сначала 23505, затем много сообщений 25P02. С какого события начать?",
     "Найди первое нарушение уникальности. Последующие команды попали в прерванную транзакцию. Определи, какая часть работы должна откатиться и где программа обязана обработать первую ошибку."), checkout)

sql("undo","Отмени пробную метку",
    "В открытой транзакции уже записан чек 2, создана точка attempt и добавлена метка draft. Отмени шаг после точки и добавь к чеку 2 метку paid. Оставь транзакцию открытой. Нельзя завершать её или удалять строки вручную.\nПример\nЧек 2 остаётся. Пробные записи после attempt исчезают. Для чека 2 должна появиться метка paid.",
    "Проверка поместит после точки и ещё одну пробную запись. Результат до фиксации должен оставаться локальным.",
    "ROLLBACK TO attempt не отменяет чек, созданный до точки.",
    "ROLLBACK TO attempt;\nINSERT INTO tag VALUES(2,'paid');",
    """    db.execute("BEGIN")
    db.execute("INSERT INTO receipt VALUES(2,700)")
    db.execute("SAVEPOINT attempt")
    db.execute("INSERT INTO tag VALUES(2,'draft')")
    db.execute("INSERT INTO receipt VALUES(3,10)")
    db.execute("SELECT set_config('forge.phase','draft',true)")
    db.execute(source)
    assert db.info.transaction_status==psycopg.pq.TransactionStatus.INTRANS,"Не закрывай транзакцию"
    assert db.execute("SELECT current_setting('forge.phase',true)").fetchone()[0]!='draft',"Откатись к attempt"
    assert db.execute("SELECT * FROM receipt ORDER BY id").fetchall()==[(1,500),(2,700)],"Проверь границу отката"
    assert db.execute("SELECT * FROM tag ORDER BY receipt_id").fetchall()==[(1,'paid'),(2,'paid')],"Проверь метки"
    with connect("reader") as reader:
        assert reader.execute("SELECT * FROM receipt").fetchall()==[(1,500)],"Чек виден слишком рано"
    db.execute("ROLLBACK")""")

sql("recover","Продолжи после 23505",
    "До ошибки добавлен чек 2 и создана точка optional_step. Затем INSERT дублирующей метки завершился ошибкой уникальности. Восстанови рабочее состояние транзакции, сними точку optional_step и добавь метку reviewed к чеку 2. Не выполняй COMMIT.\nПример\nПосле нарушения уникальности 23505 чек 2 сохраняется. К нему добавляется reviewed. Точка optional_step больше недоступна.",
    "В начале выполнения сервер уже отклоняет обычные запросы. Полный откат потеряет чек.",
    "Используй ROLLBACK TO, затем RELEASE и только потом INSERT.",
    "ROLLBACK TO optional_step;\nRELEASE optional_step;\nINSERT INTO tag VALUES(2,'reviewed');",
    """    for total in [230,890]:
        db.execute("BEGIN")
        db.execute("INSERT INTO receipt VALUES(2,%s)",(total,))
        db.execute("SAVEPOINT optional_step")
        try: db.execute("INSERT INTO tag VALUES(1,'paid')")
        except psycopg.errors.UniqueViolation: pass
        db.execute(source)
        assert db.info.transaction_status==psycopg.pq.TransactionStatus.INTRANS,"Нужна открытая транзакция"
        assert db.execute("SELECT * FROM receipt ORDER BY id").fetchall()==[(1,500),(2,total)],"Потерян исходный чек"
        assert db.execute("SELECT * FROM tag ORDER BY receipt_id").fetchall()==[(1,'paid'),(2,'reviewed')],"Проверь метки"
        try: db.execute("RELEASE optional_step")
        except psycopg.errors.InvalidSavepointSpecification: pass
        else: raise AssertionError("Точка optional_step осталась открыта")
        db.execute("ROLLBACK")""")


sql_variant("entry","Убрать только скидку",
    "В открытой транзакции создан чек 2 и точка order_open, затем добавлена метка confirmed и создана точка discount. После discount пробно изменились сумма и метки. Отмени все пробные изменения, сними только discount. Сохрани order_open и оставь транзакцию открытой.",
    "ROLLBACK TO discount; RELEASE discount;",
    """    for total in (720,930):
        db.execute("BEGIN")
        db.execute("INSERT INTO receipt VALUES(2,%s)",(total,))
        db.execute("SAVEPOINT order_open")
        db.execute("INSERT INTO tag VALUES(2,'confirmed')")
        db.execute("SAVEPOINT discount")
        db.execute("UPDATE receipt SET total=total-50 WHERE id=2")
        db.execute("INSERT INTO tag VALUES(2,'bonus')")
        db.execute(source)
        assert db.info.transaction_status==psycopg.pq.TransactionStatus.INTRANS, "Транзакция закрыта"
        assert db.execute("TABLE receipt ORDER BY id").fetchall()==[(1,500),(2,total)], "Сверь сумму до скидки"
        assert db.execute("TABLE tag ORDER BY receipt_id").fetchall()==[(1,'paid'),(2,'confirmed')], "Не теряй подтверждение"
        db.execute("SAVEPOINT probe")
        try: db.execute("RELEASE discount")
        except psycopg.errors.InvalidSavepointSpecification: db.execute("ROLLBACK TO probe")
        else: raise AssertionError("Сними discount")
        db.execute("ROLLBACK TO order_open")
        assert db.execute("TABLE tag").fetchall()==[(1,'paid')], "Нужна прежняя точка order_open"
        db.execute("ROLLBACK")""")

sql_variant("exam","Сохранить чек после ошибки суммы",
    "До SAVEPOINT extras записан чек 2. Затем появилась пробная метка, создана вложенная точка price и нарушен CHECK положительной суммы. Откати весь пакет дополнений, включая пробную метку, освободи обе точки и пометь чек 2 как manual. Транзакцию не закрывай. Первоначальную сумму сохрани.",
    "ROLLBACK TO extras; RELEASE extras; INSERT INTO tag VALUES(2,'manual');",
    """    for total in (310,480):
        db.execute("BEGIN")
        db.execute("INSERT INTO receipt VALUES(2,%s)",(total,))
        db.execute("SAVEPOINT extras")
        db.execute("INSERT INTO tag VALUES(2,'trial')")
        db.execute("SAVEPOINT price")
        try: db.execute("UPDATE receipt SET total=0 WHERE id=2")
        except psycopg.errors.CheckViolation: pass
        db.execute(source)
        assert db.info.transaction_status==psycopg.pq.TransactionStatus.INTRANS, "Нужна прежняя транзакция"
        assert db.execute("TABLE receipt ORDER BY id").fetchall()==[(1,500),(2,total)], "Не теряй чек"
        assert db.execute("TABLE tag ORDER BY receipt_id").fetchall()==[(1,'paid'),(2,'manual')],"Проверь метки обеих продаж"
        with connect("reader") as reader:
            assert reader.execute("TABLE receipt").fetchall()==[(1,500)], "Чек уже зафиксирован"
        for point in ['price','extras']:
            db.execute("SAVEPOINT probe")
            try: db.execute("RELEASE "+point)
            except psycopg.errors.InvalidSavepointSpecification: db.execute("ROLLBACK TO probe")
            else: raise AssertionError("Осталась точка "+point)
        db.execute("ROLLBACK")""")


journal = """CREATE TABLE marker(label text PRIMARY KEY, pos pg_lsn NOT NULL);
INSERT INTO marker VALUES('start',pg_current_wal_insert_lsn());
CREATE TABLE parcel(id int PRIMARY KEY, note text NOT NULL);
INSERT INTO parcel SELECT i,md5(i::text) FROM generate_series(1,2000) i;
INSERT INTO marker VALUES('finish',pg_current_wal_insert_lsn());"""

lesson(139,"Как WAL переживает сбой",
    "Измерь объём журнала и различи запись в память, передачу системе и устойчивое сохранение.",
    ("Граница синхронизации", "Измеряем состояние локального сервера в один момент.", "Запись журнала до 0/190\nСинхронизация до 0/170\nМетка 0/180", "Сравни позицию метки с обеими границами.",
     "Подтверждена ли устойчивая запись до метки?", "Нет", "Да", "Метка уже достигнута при записи, но пока опережает границу синхронизации."),
    [
    ("Порядок записи на диск", "Один заказ меняет несколько страниц таблиц и индексов. Синхронно записывать каждую из них при каждой покупке дорого. PostgreSQL сначала формирует журнал предзаписи WAL. Прежде чем изменённая страница попадёт на постоянное хранилище, соответствующие записи журнала должны быть сохранены. При обычной синхронной фиксации локальной транзакции сервер ждёт сохранения WAL до записи о COMMIT включительно. Сами страницы данных могут быть записаны позже."),
    ("Позиция в журнале", "LSN задаёт позицию в потоке WAL. Для двух позиций 0/120 и 0/180 разница составляет 0x60, то есть 96 байт. Функция pg_wal_lsn_diff принимает сначала конечную, затем начальную позицию. Разность охватывает журнал всего кластера, включая работу других сессий. По ней нельзя напрямую определить размер одного заказа. Если одной метки нет, измерение невозможно. Нулевая разность означает совпадение двух известных позиций."),
    ("Создание, запись и синхронизация", "pg_current_wal_insert_lsn показывает текущую позицию вставки в журнал. pg_current_wal_lsn показывает позицию записи в файловую систему. pg_current_wal_flush_lsn показывает границу локальной синхронизации с постоянным хранилищем. Для проверки конкретной метки сравни её с последней границей, включая равенство. Это не подтверждает доставку на реплику. При отдельных вызовах функции могут наблюдать разные моменты работы сервера."),
    ("Восстановление после сбоя", "Контрольная точка ограничивает объём работы при запуске. Начиная с нужной позиции PostgreSQL повторяет изменения WAL, которые могли не попасть на страницы данных до остановки. Статус транзакции определяет видимость её версий. Такое восстановление возвращает базу в согласованное состояние. Ошибочное удаление, подтверждённое COMMIT до сбоя, тоже будет учтено. Чтобы вернуться к состоянию перед ним, потребуется отдельная копия и заранее сохранённый журнал."),
    ("Измерение с откатом", "Посмотри значения marker, затем выполни EXPLAIN (ANALYZE, WAL) для UPDATE внутри учебной транзакции. Поле WAL bytes показывает объём записей, созданных оператором. ROLLBACK отменит результат изменения parcel для последующих чтений. При этом позиция журнала назад не сдвинется. Откат сам является частью истории работы сервера.",
     "$ psql -c 'TABLE marker'\n$ psql -c 'BEGIN; EXPLAIN (ANALYZE, WAL) UPDATE parcel SET note=upper(note); ROLLBACK;'")
    ],
    "SELECT pg_current_wal_insert_lsn() AS inserted,\n       pg_current_wal_lsn() AS written,\n       pg_current_wal_flush_lsn() AS flushed;",
    ("Три функции показывают текущее состояние работающего сервера. На спокойном стенде все позиции могут совпасть. Во время записи каждая функция читает своё значение в момент вызова, так что три колонки не образуют одновременного снимка.",
     "Разность позиций равна размеру новых строк?", "Нет. Учитываются служебные записи, индексные изменения и иногда полные образы страниц."),
    ("После импорта вырос объём WAL","В таблицу добавили 10 МБ строк, а журнал вырос заметно сильнее. С чего начать?",
     "Сравни две одинаковые загрузки по EXPLAIN (ANALYZE, WAL) на отдельном стенде. Обрати внимание на индексы и число полных образов страниц. Не отключай защиту данных ради красивой цифры."),journal)

sql("bytes","Расстояние между метками",
    "В таблице marker найди позиции pos по значениям label start и finish. Верни ровно одну строку с одним числом — расстоянием от start до finish в байтах. Если хотя бы одной метки нет, всё равно верни строку, но со значением NULL. Игнорируй другие метки.\nПример\nstart = 0/100, finish = 0/180 → 128 байтов. Если метки finish нет, верни одну строку с NULL, не ноль.",
    "Строковое представление позиции не подходит для обычной арифметики.",
    "Передай два скалярных подзапроса в pg_wal_lsn_diff.",
    "SELECT pg_wal_lsn_diff((SELECT pos FROM marker WHERE label='finish'), (SELECT pos FROM marker WHERE label='start'));",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE marker AS TABLE public.marker")
    for step in range(3):
        if step==1: db.execute("INSERT INTO marker VALUES('other','F/0'); UPDATE marker SET pos='1/10' WHERE label='finish'; UPDATE marker SET pos='0/FFFFFFF0' WHERE label='start'")
        if step==2: db.execute("DELETE FROM marker WHERE label='start'")
        val=db.execute("SELECT (SELECT pos FROM marker WHERE label='finish')-(SELECT pos FROM marker WHERE label='start')").fetchall()
        assert db.execute(source).fetchall()==val,"Проверь порядок позиций и поведение без метки"
    db.execute("ROLLBACK")""")

sql("flush","Какие отметки уже сохранены",
    "Выведи в алфавитном порядке только label меток, позиция которых не дальше текущей локальной границы flush включительно. Учитывай все имена. Не меняй данные.\nПример\nПри границе 0/180 метки 0/100 и 0/180 подходят, 0/181 — нет. Сортируй имена выбранных меток, а не позиции.",
    "Для сравнения pg_lsn подходят обычные операторы отношений.",
    "Сравни pos с pg_current_wal_flush_lsn().",
    "SELECT label FROM marker WHERE pos <= pg_current_wal_flush_lsn() ORDER BY label;",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE marker (LIKE public.marker)")
    for a,b in [('past','later'),('z','a')]:
        db.execute("INSERT INTO marker VALUES(%s,'0/1'),(%s,'7FFFFFFF/0')",(a,b))
        want=db.execute("SELECT label FROM marker WHERE pos<=pg_current_wal_flush_lsn() ORDER BY label").fetchall()
        assert db.execute(source).fetchall()==want,"Проверь границу flush, порядок и состав результата"
    db.execute("ROLLBACK")""")

sql("entry","Метки впереди синхронизации",
    "Выведи в алфавитном порядке label меток, позиция которых строго больше текущей локальной границы flush. Не меняй данные.\nПример\nГраница flush 0/180: метка 0/181 подходит, 0/180 уже нет.",
    "Сравнивай pg_lsn оператором >, а не строки.",
    "Используй сравнение pos > pg_current_wal_flush_lsn() и ORDER BY label.",
    "SELECT label FROM marker WHERE pos > pg_current_wal_flush_lsn() ORDER BY label;",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE marker AS TABLE public.marker")
    db.execute("INSERT INTO marker VALUES('z','0/1'),('a','FFFFFFFF/0')")
    want=db.execute("SELECT label FROM marker WHERE pos > pg_current_wal_flush_lsn() ORDER BY label").fetchall()
    assert db.execute(source).fetchall()==want,"Проверь строгую границу и сортировку"
    db.execute("ROLLBACK")""")

sql("exam","Самая поздняя метка",
    "Верни label метки с максимальной позицией pos. Если таких меток несколько, выбери алфавитно первую. Верни ровно одну строку; при пустой таблице верни пустой результат.\nПример\nЕсли у меток a и b одинаковая максимальная позиция, верни a.",
    "Сортировка по позиции по убыванию, затем по label по возрастанию.",
    "Сначала выбери максимальную позицию, затем при равенстве минимальный label.",
    "SELECT label FROM marker ORDER BY pos DESC, label LIMIT 1;",
    """    db.execute("BEGIN")
    db.execute("CREATE TEMP TABLE marker AS TABLE public.marker")
    db.execute("INSERT INTO marker VALUES('b','2/0'),('a','2/0'),('c','1/0')")
    want=db.execute("SELECT label FROM marker ORDER BY pos DESC,label LIMIT 1").fetchall()
    assert db.execute(source).fetchall()==want,"Проверь выбор максимальной метки и равенство позиций"
    db.execute("ROLLBACK")""")

receipt_log = """CREATE TABLE deliveries(id int PRIMARY KEY, label text NOT NULL);
INSERT INTO deliveries VALUES(1,'before');"""

lesson(140,"Восстановление до ошибочного удаления",
    "Собери физическую копию и восстанови второй кластер до выбранной точки журнала.",
    ("Непрерывность журнала", "Для цели после базовой копии требуются три последовательных сегмента.", "В архиве есть сегменты 1 и 3. Цель в сегменте 3.", "Других источников журнала нет.",
     "Можно ли восстановить копию до цели?", "Нет", "Да", "Между копией и целью пропущены изменения. Наличие последнего сегмента не восстанавливает недостающие записи."),
    [
    ("Физическая копия и журнал", "Физическая копия содержит файлы всего кластера. Во время копирования сервер принимает изменения, поэтому страницы могут относиться к разным моментам. WAL позволяет привести их к согласованному состоянию. Чтобы восстановиться на выбранный момент после окончания копирования, нужен непрерывный журнал до цели. Такой способ называют восстановлением на момент времени, или PITR. Логический архив pg_dump нельзя использовать как исходный каталог для воспроизведения WAL."),
    ("Получение базовой копии", "В первом задании переменная DEST содержит путь назначения. Для pg_basebackup укажи его через -D в двойных кавычках. Формат -Fp создаёт обычное дерево файлов. При -X stream дополнительное подключение получает WAL во время копирования. Параметр -c fast ускоряет начальную контрольную точку ценой всплеска дисковой нагрузки. В лаборатории объём невелик. pg_verifybackup проверяет содержимое по манифесту, а pg_controldata позволяет сопоставить идентификатор кластера. Эти проверки не заменяют запуск восстановленной копии."),
    ("Граница восстановления", "После создания заказа 2 и перед его удалением администратор вызвал pg_create_restore_point с именем before_cleanup. Это именованная позиция в WAL. Создать её задним числом невозможно. Во втором задании сегменты уже сохранены в /tmp/lesson-wal. Если промежуточный сегмент потерян, сервер не сможет пропустить пробел и продолжить с целевой записи."),
    ("Запуск отдельного сервера", "PGDATA указывает на каталог копии, ARCHIVE — на каталог архива. Создай recovery.signal только в копии. В postgresql.auto.conf допиши параметры через >>, сохраняя прежние значения. В restore_command сервер подставит запрошенное имя файла вместо %f, а путь назначения вместо %p. Параметр recovery_target_name указывает подготовленную метку. Действие promote переводит копию в самостоятельный режим по достижении цели. Проверка запускает её на порту 5541."),
    ("Контроль результата", "На исходном сервере остались заказы 1 и 3. На восстановленном должны быть 1 и 2. Сравни адрес подключения и идентификаторы до переноса. Замена рабочей базы копией потеряет законный заказ 3. Для выборочного возврата сначала проверь зависимости заказа 2. При планировании восстановления фиксируют допустимый интервал потери данных (RPO) и целевое время возобновления работы (RTO). Последнее измеряют до готовности приложения, включая проверку данных.",
     "$ psql -c 'TABLE deliveries'\n$ pg_basebackup --version")
    ],
    "SELECT current_database(), id, label\nFROM deliveries ORDER BY id;",
    ("Запрос читает исходный сервер. В первом задании увидишь начальную запись 1. Во втором после удаления останутся 1 и 3. Заказ 2 ищи в результате запуска восстановленной копии. Одинаковое имя базы на двух серверах само по себе не помогает их различить.",
     "Что произойдёт при разрыве цепочки WAL до цели?", "Сервер не сможет дойти до выбранной точки. Поздние файлы не заменяют пропущенный сегмент."),
    ("Вернули заказ и потеряли новые","Коллега предлагает заменить текущую базу восстановленной, ведь заказ 2 снова на месте. Что проверить?",
     "В копии нет заказа 3. Сравни изменения после точки восстановления и согласуй способ возврата пропавших данных. Для единичной потери обычно разумно проверить точечное восстановление на отдельном стенде."),receipt_log)

base_check = """set -eu
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export DEST="$d/base"
bash -eu pipeline.sh
test -f "$DEST/backup_manifest" || { echo 'Не найден backup_manifest в DEST'; exit 1; }
test -f "$DEST/PG_VERSION"
test -f "$DEST/backup_label"
pg_verifybackup "$DEST"
primary=$(psql -XAtqc 'SELECT system_identifier FROM pg_control_system()')
LC_ALL=C pg_controldata "$DEST" | grep -Eq "system identifier: +$primary$" || { echo 'Нужна копия текущего кластера'; exit 1; }
"""

task("base","Сделай физическую копию",
    "В pipeline.sh запусти pg_basebackup. Каталог назначения передан в переменной DEST. Нужен обычный файловый формат с манифестом и необходимым WAL. Попроси быстрый checkpoint для небольшого стенда. Подключение уже настроено.\nПример\nЕсли DEST=/tmp/copy, файл backup_manifest ожидается прямо в /tmp/copy. Не создавай дополнительный каталог внутри DEST.",
    "Проверка выделяет новый путь при каждом запуске и проверяет манифест утилитой pg_verifybackup. Для ручного запуска задай новый путь, например DEST=/tmp/mybackup bash pipeline.sh.",
    "Используй -D для каталога, -X stream для WAL и -c fast для контрольной точки.",
    'pg_basebackup -D "$DEST" -X stream -c fast',base_check,
    file="pipeline.sh",starter='# Переменная DEST уже содержит новый путь.\n')

# A short, sealed WAL range, local to this disposable cluster. No host paths.
seed = """set -eu
mkdir -m 700 /tmp/lesson-wal
pg_basebackup -D /tmp/lesson-base -X stream -c fast
psql -X -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO deliveries VALUES (2,'keep');
SELECT pg_create_restore_point('before_cleanup');
DELETE FROM deliveries WHERE id=2;
INSERT INTO deliveries VALUES (3,'later');
SELECT pg_switch_wal();
SQL
for file in /tmp/forgepg/pg_wal/00000001????????????????; do
    cp "$file" /tmp/lesson-wal/
done
"""

recover_check = """set -eu
d=$(mktemp -d)
export PGDATA="$d/copy" ARCHIVE=/tmp/lesson-wal
cp -a /tmp/lesson-base "$PGDATA"
cleanup() {
    if test -f "$PGDATA/postmaster.pid"; then
        pg_ctl -D "$PGDATA" -m immediate -w -t 5 stop >/dev/null 2>&1 || true
    fi
    rm -rf -- "$d"
}
trap cleanup EXIT
bash -eu pipeline.sh
test -f "$PGDATA/recovery.signal" || { echo 'Не создан recovery.signal'; exit 1; }
pg_ctl -D "$PGDATA" -l "$d/recovery.log" -w -t 18 -o "-p 5541 -k $d -c listen_addresses='' -c shared_buffers=16MB -c hot_standby=off" start || { tail -14 "$d/recovery.log"; exit 1; }
grep -Fq 'before_cleanup' "$d/recovery.log" || { echo 'Сервер не остановился на именованной точке'; exit 1; }
actual=$(psql -X -h "$d" -p 5541 -Atq -v ON_ERROR_STOP=1 -c "SELECT id,label FROM deliveries ORDER BY id")
printf 'Восстановленная копия\n%s\n' "$actual"
test "$actual" = "$(printf '1|before\n2|keep')" || { echo 'Проверь целевую точку'; exit 1; }
test "$(psql -XAtq -c 'SELECT id,label FROM deliveries ORDER BY id')" = "$(printf '1|before\n3|later')" || { echo 'Изменился исходный сервер'; exit 1; }
"""

task("target","Верни заказ 2 отдельно",
    "В pipeline.sh подготовь уже развёрнутую копию в PGDATA. Создай recovery.signal. Допиши в postgresql.auto.conf команду копирования архивного файла из ARCHIVE, цель before_cleanup и действие promote. Сервер запустит проверка. Исходная база должна сохранить заказы 1 и 3, копия — 1 и 2.\nПример\nДо запуска копии в рабочей базе заказы 1 и 3. После восстановления в копии 1 и 2, в рабочей по-прежнему 1 и 3.",
    "Переменные PGDATA и ARCHIVE передаются только при проверке. Исходный архив можно посмотреть командой ls /tmp/lesson-wal. Для каждой попытки выделяется свежая копия.",
    "Используй touch и cat >> с here-document без кавычек вокруг ограничителя. Внутри restore_command нужны cp $ARCHIVE/%f %p, затем recovery_target_name и recovery_target_action.",
    """touch "$PGDATA/recovery.signal"
cat >> "$PGDATA/postgresql.auto.conf" <<CONF
restore_command = 'cp $ARCHIVE/%f %p'
recovery_target_name = 'before_cleanup'
recovery_target_action = 'promote'
CONF""",recover_check,setup=seed,file="pipeline.sh",
    starter="# Работай с копией в PGDATA. Сервер запустит проверка.\n")

for key in ("140-base", "140-target"):
    tasks[key]["physical_backup"] = True


_manifest_check = base_check + """grep -q '"Checksum-Algorithm": "SHA256"' "$DEST/backup_manifest" || { echo 'Нужен SHA256 в манифесте'; exit 1; }
"""
task("entry","Копия с контрольными суммами SHA256",
    "В pipeline.sh запусти pg_basebackup в каталог из DEST в обычном файловом формате. Передавай WAL потоком и попроси быстрый checkpoint. В манифесте резервной копии алгоритм контрольных сумм должен быть SHA256. Подключение уже настроено.\nПример\nВ DEST есть backup_manifest с Checksum-Algorithm SHA256, pg_verifybackup проходит успешно.",
    "Проверка выделяет новый каталог при каждом запуске и читает манифест.",
    "Добавь к pg_basebackup параметр --manifest-checksums=SHA256.",
    'pg_basebackup -D "$DEST" -X stream -c fast --manifest-checksums=SHA256',
    _manifest_check, file="pipeline.sh", starter="# Переменная DEST уже содержит новый путь.\n")
tasks["140-entry"]["physical_backup"] = True

_seed_exam = seed.replace("before_cleanup", "keep_two")
_recover_exam = recover_check.replace("before_cleanup", "keep_two")
task("exam","Вторая цель восстановления",
    "В pipeline.sh подготовь восстановление уже развёрнутой копии в PGDATA на именованную точку keep_two. Создай recovery.signal, допиши restore_command с архивом ARCHIVE, recovery_target_name keep_two и recovery_target_action promote. Проверка запустит копию на порту 5541. Исходная база должна сохранить заказы 1 и 3, копия — 1 и 2.\nПример\nПосле остановки восстановления в копии заказы 1|before и 2|keep, в рабочей базе 1|before и 3|later.",
    "Точка называется keep_two. Не меняй исходную базу.",
    "touch recovery.signal и допиши restore_command, recovery_target_name, recovery_target_action в postgresql.auto.conf.",
    """touch "$PGDATA/recovery.signal"
cat >> "$PGDATA/postgresql.auto.conf" <<CONF
restore_command = 'cp $ARCHIVE/%f %p'
recovery_target_name = 'keep_two'
recovery_target_action = 'promote'
CONF""",
    _recover_exam, setup=_seed_exam, file="pipeline.sh",
    starter="# Работай с копией в PGDATA. Сервер запустит проверка.\n")
tasks["140-exam"]["physical_backup"] = True
