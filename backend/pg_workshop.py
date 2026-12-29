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
    ("Курьер смотрит последние пять отправлений",
     "На экране всего пять строк. За ними стоит таблица со всеми отправлениями страны. Как получить ровно пять самых свежих для одного склада, не сортируя заново историю каждого дня?",
     "Склад 7    время 19    заказ 108\nСклад 7    время 19    заказ 104\nСклад 7    время 18    заказ 91",
     "Сначала выбираем склад. Внутри склада идём от новых отправлений к старым. У двух время совпало, поэтому добавим номер заказа, чтобы порядок был однозначным.",
     "Зачем сортировать ещё и по id при одинаковом времени?", "Чтобы порядок не менялся между чтениями одного набора", "Чтобы исключить дубликаты из таблицы",
     "Сортировка определяет место строки в выдаче. Сами строки она не удаляет."),
    [
    ("Как найти пять строк среди тридцати тысяч","В shipment 30 000 отправлений, по 600 на склад. Даже если показать нужно пять, без подходящего порядка придётся выяснить, какие пять самые новые. B-tree хранит ключи в отсортированном виде на страницах. На верхних уровнях разделители подсказывают, к какой странице перейти. Внизу, на листьях, лежат ключи и ссылки на версии строк. Найдя начало нужного диапазона, можно читать соседние записи по порядку."),
    ("Почему первые поля решают, где начинать","Представь каталог, в котором карточки сначала разложены по складам, внутри склада по убыванию времени, а при равенстве времени по убыванию номера. Для склада 7 можно сразу перейти к началу его карточек. На свежем стенде два последних отправления этого склада имеют одинаковое время 299. Какое вывести первым? В запросе ниже больший id решает ничью. Условие hub = 7 позволяет использовать порядок оставшихся ключей. Для общей ленты всех складов пришлось бы сравнить карточки из разных частей каталога."),
    ("Зачем брать сумму с собой","Чтобы показать стоимость, можно после поиска каждого ключа прочитать соответствующую строку таблицы. Есть и другой вариант. INCLUDE добавляет сумму в листовые записи. Теперь в индексе есть все поля, нужные запросу. Сумма не задаёт порядок и не помогает перейти к началу диапазона. Даже при Index Only Scan сервер иногда заглядывает в таблицу за проверкой видимости. Эти обращения показывает Heap Fetches."),
    ("Платим за каждое изменение","Индекс занимает место и добавляет работу при записи. Если диспетчер смотрит только открытые отправления, частичный индекс с WHERE state = 'open' оставит за бортом архив. Сравни условие запроса и предикат индекса. Планировщик должен доказать, что все нужные строки точно попадают в индекс."),
    ("Как сравнить план до и после","В терминале выполни первую команду и найди узел под Limit. Сохрани своё определение индекса в answer.sql, выполни вторую команду и повтори первую. Остался ли отдельный Sort? Как изменилось число прочитанных строк? Созданный вручную индекс останется в этой лаборатории. Для чистого опыта начни заново. Проверка использует собственную временную копию данных.",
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
    "Создай на shipment один неуникальный B-tree с ключами hub, created_at DESC, id DESC. Включи amount как дополнительное поле. Нужны все статусы. Имя произвольное, схему перед таблицей не указывай.",
    "Платёж нужен только в выдаче. Он не должен участвовать в упорядочении.",
    "Поставь INCLUDE после закрывающей скобки списка ключей.",
    "CREATE INDEX by_hub ON shipment(hub, created_at DESC, id DESC) INCLUDE (amount);",
    index_before+"""    assert (keys,total,names)==(3,4,['hub','created_at','id','amount']),"Проверь порядок ключей и INCLUDE"
    assert desc==[0,1,1] and predicate is None,"Нужны два DESC и все статусы"
    db.execute("ROLLBACK")""")

sql("partial","Только открытые отправления",
    "Создай один неуникальный B-tree на shipment по hub, затем id по возрастанию. Оставь только строки со state = 'open'. Никаких дополнительных полей. Используй простое равенство с колонкой слева, без имени схемы.",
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
    ("Почему пять строк стоили тридцати тысяч?",
     "Клиент получил короткий список. Сервис потратил почти всё время на поиск кандидатов. Чтобы увидеть эту работу, запросим у PostgreSQL план — дерево операций, которые сервер выбрал для запроса.",
     "Limit             actual rows=5\n  Sort            actual rows=5\n    Seq Scan      actual rows=600\n    Rows Removed by Filter=29400",
     "Сканирование передало сортировке 600 строк, отбросив ещё 29 400. Сортировка отдала родителю пять. Количество возвращённых строк не говорит, сколько пришлось прочитать.",
     "Сколько строк проверил Seq Scan в этом примере при loops=1?", "30 000", "600",
     "Сложи прошедшие фильтр и отброшенные строки. В примере один проход без параллельных работников."),
    [
    ("Что ожидал планировщик","Пришёл отчёт о задержке. В плане видно cost=0.00..650.00. Это не обещание уложиться в 650 миллисекунд. Слева оценка затрат до первой строки, справа — на получение всех строк узла. Единицы условные. EXPLAIN показывает оценки. EXPLAIN ANALYZE исполняет команду, поэтому в нём появляются фактические строки и время. Изменяющий запрос при этом действительно изменит данные. Для первого опыта возьми SELECT."),
    ("Что читает родитель","Верхний узел запрашивает строки у дочерних. Для разбора посмотри на нижний источник и поднимайся к результату. Сортировке без готового порядка обычно нужны все кандидаты. Упорядоченное чтение из подходящего индекса иногда позволяет LIMIT завершить работу раньше."),
    ("Сколько строк прошло через узел","В строке actual rows=3 loops=100 значение rows означает среднее за один запуск узла. Через узел прошло около 300 строк. Из-за округления это оценка. Сравнивай плановые и фактические строки за один запуск. Чтобы понять общий объём работы, учти число повторов. Время родительского узла включает работу дочерних, поэтому сумма времён всех узлов завысит итог."),
    ("Почему прежний план перестал подходить","Изначально запрос одного склада выбирает одну пятидесятую таблицы. Завтра привезут партию из десятков тысяч записей одного нового склада. По старой статистике планировщик не знает, насколько часто встречается новый номер. Команда ANALYZE таблица (столбец) обновляет статистику для выбранного поля. Её запускают отдельно. EXPLAIN ANALYZE измеряет запрос и сам по себе эту статистику не обновляет."),
    ("Что означает BUFFERS","Shared Hit означает, что нужный блок нашёлся в общих буферах PostgreSQL. Shared Read означает, что его запросили у системы. При этом блок уже мог быть в файловом кеше ОС. Для временных таблиц проверки ищи Local Hit и Local Read. Начни сравнение с числа строк, возвращаемых узлом, и с объёма чтения. Миллисекунды меняются даже между повторениями одного запроса.",
     "$ psql -c 'EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM shipment WHERE hub=7'"),
    ],
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)\nSELECT amount FROM shipment WHERE hub=4 AND state='open';",
    ("Результат — массив с одним объектом. Поле Plan содержит корневой узел. Найди Plan Rows, Actual Rows и Actual Loops. При одном проходе Actual Rows соответствует числу выбранных отправлений. Для сравнения вернись к обычному SELECT count(*) с этим же фильтром.",
     "Обязательно ли Seq Scan означает проблему?", "Нет. Для маленькой таблицы или большой доли строк один последовательный проход может оказаться дешевле множества обращений по индексу."),
    ("Запрос стал медленнее в десять раз","На тестовой базе он выбирал 1% строк, а после импорта почти половину. Нужно ли сразу запретить последовательное чтение?",
     "Сначала сравни Plan Rows и Actual Rows и проверь актуальность статистики. При изменении распределения оптимальный способ чтения тоже может измениться."),feed)

sql("plan","Сними фактический план",
    "Добавь к готовому SELECT команду EXPLAIN с выполнением, подсчётом буферов и выводом JSON. Сохрани фильтр. Проверка добавит отправления и повторит измерение. Конкретный тип сканирования не требуется.",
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
    "Обнови статистику распределения shipment.hub командой ANALYZE. При проверке в отдельную таблицу shipment загрузят много строк с одним новым складом. Схему не указывай. Данные менять нельзя.",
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
    ("Один товар, два остатка",
     "В 9 утра начался отчёт с постоянным снимком. В 9:01 касса приняла поставку. В 9:02 администратор запустил VACUUM. Если старая строка уже никому не продаётся, почему база не может сразу освободить её место?",
     "Отчёт видит    id 1   qty 5\nКасса видит    id 1   qty 6",
     "Обе сессии подключены к одному серверу. Отчёт продолжает читать версию, которая была видна при получении снимка.",
     "Может ли обычный VACUUM убрать версию, всё ещё нужную открытому снимку?", "Нет", "Да",
     "Сборка учитывает видимость для других транзакций. Старый снимок может удерживать устаревшие версии."),
    [
    ("Одна полка, две версии","Касса видит на полке шесть упаковок, а начатый раньше отчёт по-прежнему показывает пять. Номер полки id один и тот же. При UPDATE PostgreSQL создаёт новую версию строки, а старую некоторое время сохраняет. Это часть механизма MVCC, который даёт разным читателям согласованные версии данных. У версии есть xmin — идентификатор создавшей её транзакции, и ctid — положение в файле таблицы. У товара устойчивый ключ id. Физическое место для ссылки на товар не годится."),
    ("Когда выбирается снимок","Снимок определяет, чьи изменения транзакция может видеть. В Read Committed обычный SELECT получает новый снимок с каждой командой. В Repeatable Read снимок для чтений закрепляется при первой команде, требующей снимка. Сам BEGIN ещё не читает данные. Свои изменения транзакция видит отдельно."),
    ("Почему уборка должна подождать","Представь, что VACUUM сразу убрал версию с пятью упаковками. Тогда старому отчёту нечего было бы показать при повторном чтении. Пока подходящий снимок ещё может потребовать эту версию, убирать её рано. После окончания отчёта версия может стать доступной для очистки. Обычный VACUUM освобождает место для повторного использования внутри таблицы. Файл на диске не обязан уменьшиться. VACUUM FULL переписывает таблицу и требует гораздо более сильной блокировки."),
    ("Как уборка связана с индексом","В карте видимости PostgreSQL может отметить страницу, все записи которой видны всем транзакциям. При Index Only Scan такой признак позволяет обойтись без обращения к таблице за проверкой видимости. Изменения на странице могут сбросить отметку. VACUUM (ANALYZE) сочетает уборку и сбор статистики. Запускай его отдельной командой вне BEGIN. В работающем сервисе эти операции обычно выполняет autovacuum."),
    ("Как прочитать четыре строки эксперимента","Скрипт versions.py открывает две сессии. Сравни вывод отчёта до поставки и после VACUUM. Все три поля должны совпадать у этих двух чтений. Теперь сравни вывод кассы с новым отчётом после COMMIT. Они показывают новую версию. Каждый повтор скрипта добавляет ещё одну упаковку. Важны пары совпадающих строк, а не конкретные номера транзакций.",
     "$ python3 versions.py")
    ],
    "SELECT id, qty, xmin, ctid\nFROM shelf ORDER BY id;",
    ("В записи ctid вида (0,2) первое число обозначает блок, второе — позицию внутри него. Служебные поля имеют собственные типы. Когда задан текстовый контракт, приведи каждое поле к text. Например, SELECT ctid::text FROM shelf выводит положение версии как строку.",
     "Можно ли сортировать события приложения по xmin?", "Нет. Номера транзакций не задают порядок фиксации, а пространство обычных идентификаторов циклическое."),
    ("Таблица не худеет","После VACUUM размер файла прежний. Означает ли это, что обслуживание не сработало?",
     "Проверь, появились ли страницы, пригодные для повторного использования, и нет ли старых снимков. Сравни скорость роста при следующих записях. Один размер файла не отвечает на эти вопросы."),
    inventory,write("versions.py",observe)+"\n"+snapshot_setup)

sql("versions","Две версии одной полки",
    "В одном SELECT верни для id=1 четыре поля в порядке id, qty, xmin в виде text и ctid в виде text. Проверка прочитает ответ до и после обновления из другой сессии.",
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
    "Одной командой выполни обычный VACUUM со сбором статистики по shelf. Не переписывай таблицу через FULL. Проверка использует собственную временную shelf и сравнивает её физический файл, данные, карту видимости и статистику.",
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
    ("Одна касса зависла, вторая продаёт",
     "Склад начал сверку полки 1 и забыл закончить транзакцию. Касса пытается уменьшить остаток. Запрос почти не расходует процессор, но покупатель всё ждёт.",
     "A   BEGIN → SELECT … FOR UPDATE\nБ   UPDATE той же строки → ожидание",
     "Блокировка защищает строку до завершения транзакции. Клиент A может уже ничего не делать, а его транзакция всё ещё открыта.",
     "Освободится ли строка сразу после получения результата SELECT FOR UPDATE внутри открытой транзакции?", "Нет", "Да",
     "Блокировка строки обычно сохраняется до COMMIT или ROLLBACK."),
    [
    ("Почему чтение работает, а продажа ждёт","На складе сверяют полку 1 и удерживают её через SELECT FOR UPDATE. Обычный SELECT по-прежнему может прочитать видимую версию остатка. Конкурирующий UPDATE этой же строки будет ждать освобождения блокировки, если не сработает таймаут. У другой полки свой номер, и её можно менять независимо. Быстрый SELECT и медленный UPDATE при одинаковом условии — повод проверить ожидание блокировки."),
    ("Как прочитать зависимость","У сеанса PostgreSQL есть номер серверного процесса pid. Представление pg_stat_activity показывает состояние, тип ожидания и имя подключения application_name. Функция pg_blocking_pids(pid) принимает номер ожидающего и возвращает массив блокирующих PID. В массиве может быть несколько номеров. Если блокирующий процесс сам ждёт другой ресурс, пройди по цепочке дальше."),
    ("Ждать, отказать или пропустить","Если покупатель выбрал конкретную полку, переход к следующей изменит смысл запроса. Для блокировки строки через FOR UPDATE вариант NOWAIT сразу вернёт ошибку 55P03, если строка занята. Вариант SKIP LOCKED нужен там, где работу можно взять из другой строки. Он пропустит занятую полку. Пустая выдача с этим вариантом может означать, что все подходящие строки сейчас заняты."),
    ("Когда ожидание взаимно","Если A удерживает первую полку и ждёт вторую, а Б удерживает вторую и ждёт первую, появился цикл. PostgreSQL обнаруживает взаимную блокировку и отменяет одну из транзакций. Захватывай одинаковые ресурсы в согласованном порядке. При ошибке 40P01 повторять следует всю транзакцию с учётом уже выполненных внешних действий."),
    ("Почему номера не совпадают с примером","Скрипт locks.py удерживает строку, запускает изменение из второй сессии и показывает зависимости до и после снятия блокировки. После завершения скрипта массив уже пуст. Во время проверки создаётся новый конфликт. Для поиска используй имя ожидающего подключения checkout из условия. Номер процесса из терминала к новому опыту не относится.",
     "$ python3 locks.py")
    ],
    "SELECT pid, application_name, state,\n       pg_blocking_pids(pid) AS blockers\nFROM pg_stat_activity\nWHERE datname = current_database();",
    ("Пустой массив означает, что функция сейчас не видит блокирующих процессов. Сессия всё равно может ждать сеть или диск.",
     "Почему опасно завершать любую долгую сессию?", "Она может быть жертвой ожидания. Начни с цепочки, возраста транзакции и владельца операции."),
    ("Минута на оплату","Приложение обращается к платёжной системе, пока удерживает блокировку строки. Что изменить?",
     "Сократи транзакцию до локальных изменений. Зафиксируй промежуточное состояние заказа, а сетевую операцию свяжи с ним через устойчивый идентификатор. Продумай повтор и отмену."), inventory,write("locks.py",locking_demo))

sql("blockers","Найди пару процессов",
    "Верни две колонки целых чисел. Первая — pid ожидающей сессии checkout, вторая — pid каждого её блокирующего процесса. Проверка создаст конфликт на shelf только на время выполнения ответа.",
    "Не перепутай направление зависимости. Ожидающий известен по application_name.",
    "Используй unnest(pg_blocking_pids(pid)) в списке SELECT для строк pg_stat_activity.",
    "SELECT pid, unnest(pg_blocking_pids(pid)) FROM pg_stat_activity WHERE application_name='checkout';",
    "\n".join("    "+line for line in waiter.splitlines()))

sql("nowait","Не оставляй кассу ждать",
    "Верни id и qty полки 1 и заблокируй её FOR UPDATE. Если она занята, немедленно верни ошибку NOWAIT. Данные не меняй. Запрос выполняется внутри транзакции.",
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
    ("Чек записали, а метку уже кто-то добавил",
     "Заказ оплачен. В конце транзакции программа повторно добавляет служебную метку. Нарушена уникальность. Что теперь станет с самим чеком?",
     "BEGIN → запись чека → повтор метки → ошибка",
     "Ошибка команды в явной транзакции переводит её в состояние отказа. Следующий обычный SELECT не спасёт ситуацию. Нужно откатить транзакцию целиком или вернуться к заранее созданной точке.",
     "Можно ли создать точку сохранения уже после ошибки в прерванной транзакции?", "Нет", "Да",
     "Точка должна существовать до команды, которую собираешься отменить."),
    [
    ("Где заканчивается одна операция","Представь, что запись чека и его обязательная метка должны появиться вместе. В режиме автоматической фиксации две отдельные команды могут стать двумя транзакциями. Если вторая завершится ошибкой, первая уже видна другим. BEGIN объединяет шаги. COMMIT делает итог доступным новым снимкам, ROLLBACK отменяет незавершённые изменения."),
    ("Что запоминает SAVEPOINT","Внутри открытой транзакции SAVEPOINT даёт имя моменту, к которому можно вернуться. В примере чек появился до точки extra, а рекламная метка после неё. ROLLBACK TO extra отменяет только более поздние изменения. Сама точка остаётся, и к ней можно вернуться ещё раз. RELEASE extra убирает точку. До COMMIT чек по-прежнему не виден другим сессиям."),
    ("Как отличить первую ошибку от её последствий","Повтор уникальной метки вызывает ошибку 23505. Внутри явной транзакции следующая обычная команда получит 25P02. Она сообщает, что транзакция уже в состоянии ошибки. Если до сбоя была подходящая точка, сначала вернись к ней через ROLLBACK TO. Затем можно выполнить другую команду. Если такой точки нет, нужен откат всей транзакции. Для ожидаемого повтора известного ключа бывает достаточно INSERT … ON CONFLICT DO NOTHING."),
    ("Что учесть в Go","Вызови BeginTx и выполняй связанные запросы через один sql.Tx. Вызов метода пула db вместо tx может уйти в другое соединение. Обрабатывай ошибку Commit отдельно. Если связь оборвалась во время фиксации, сначала выясни результат по устойчивому ключу операции, прежде чем повторять списание."),
    ("Как увидеть, что осталось","Запусти psql, выполни пример до RELEASE включительно. До заключительной команды сравни SELECT * FROM receipt и SELECT * FROM tag. Чек 9 виден в этой сессии, а рекламной метки нет. Выполни последний ROLLBACK и посмотри на таблицы ещё раз. В answer.sql не переноси BEGIN и последнюю команду примера. Управление внешней транзакцией в обеих задачах оставлено проверке.",
     "$ psql")
    ],
    "BEGIN;\nINSERT INTO receipt VALUES (9, 300);\nSAVEPOINT extra;\nINSERT INTO tag VALUES (9, 'promo');\nROLLBACK TO extra;\nRELEASE extra;\nROLLBACK;",
    ("До последней строки внутри своей сессии ты увидишь чек 9 без promo. После полного отката исчезнет и он. Если бы внешняя транзакция завершилась через COMMIT, чек сохранился бы без метки.",
     "Может ли ROLLBACK отменить уже отправленное письмо?", "Нет. Для внешнего действия можно сохранить намерение в той же транзакции и поручить отправку отдельному обработчику."),
    ("После конфликта посыпались ошибки","В журнале сначала 23505, затем много сообщений 25P02. С какого события начать?",
     "Найди первое нарушение уникальности. Последующие команды попали в прерванную транзакцию. Определи, какая часть работы должна откатиться и где программа обязана обработать первую ошибку."), checkout)

sql("undo","Отмени пробную метку",
    "В открытой транзакции уже записан чек 2, создана точка attempt и добавлена метка draft. Отмени шаг после точки и добавь к чеку 2 метку paid. Оставь транзакцию открытой. Нельзя завершать её или удалять строки вручную.",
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
    "До ошибки добавлен чек 2 и создана точка optional_step. Затем INSERT дублирующей метки завершился ошибкой уникальности. Восстанови рабочее состояние транзакции, сними точку optional_step и добавь метку reviewed к чеку 2. Не выполняй COMMIT.",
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
    ("Сервер подтвердил заказ и выключился",
     "Изменённая страница с заказом ещё жила в памяти. После перезапуска строка нашлась. Откуда сервер узнал, что нужно восстановить?",
     "Изменение страницы → запись WAL → фиксация → запись страницы позже",
     "WAL — журнал предзаписи. В нём есть сведения для повторного применения изменений. До записи изменённой страницы на постоянный носитель соответствующая часть журнала должна быть сохранена.",
     "Обязан ли обычный синхронный COMMIT записать на диск каждую изменённую страницу таблицы?", "Нет", "Да",
     "Для локальной устойчивости при стандартных настройках критична запись WAL до позиции фиксации. Страницы данных могут быть записаны позже."),
    [
    ("Почему заказ пережил перезапуск","Допустим, покупка меняет строку заказа, остаток товара и два индекса. Эти данные лежат на разных страницах. Ждать отдельной записи каждой страницы дорого. PostgreSQL собирает сведения об изменениях в последовательном журнале WAL. К моменту успешного обычного синхронного COMMIT на надёжном локальном носителе уже есть журнал вплоть до записи о фиксации. Если на диске осталась старая страница, при запуске сервер сможет повторить недостающие изменения."),
    ("Как измерить расстояние между записями","LSN обозначает позицию в потоке байтов WAL. Запись 0/120 состоит из двух шестнадцатеричных частей. В SQL тип pg_lsn хранит позицию как единое значение. Функция pg_wal_lsn_diff вычитает вторую позицию из первой и возвращает число байтов. В marker метку start поставили перед созданием parcel, finish — после загрузки 2000 строк. Между ними попали также изменения индекса и служебные записи. У других баз этого кластера тот же журнал."),
    ("Какие байты уже в безопасности","Представь три отметки на одной шкале. Insert дошёл до 0/180 — новые данные уже в буферах WAL. Write дошёл до 0/160 — эту часть сервер передал операционной системе. Flush дошёл до 0/140 — до этой границы включительно обеспечена устойчивая запись при включённом fsync и исправном хранилище. Конец записи о фиксации в 0/140 уже достигнут, а для 0/150 нужно подождать. Само присутствие изменений в WAL не доказывает, что транзакцию зафиксировали."),
    ("Если восстановление повторит ошибку","При запуске PostgreSQL по информации о контрольной точке определяет, откуда начать повтор журнала. Сервер восстанавливает страницы, а видимость данных зависит от того, какие транзакции успели завершиться. Прерванная покупка не станет подтверждённой оттого, что её изменения попали в WAL. А вот успешно зафиксированный ошибочный DELETE переживёт перезапуск. Чтобы увидеть данные до удаления, придётся воспроизвести журнал на отдельной копии и остановиться раньше."),
    ("Зачем измерять UPDATE с откатом","Сначала посмотри на реальные позиции. Затем найди в плане строку WAL и число bytes. EXPLAIN с ANALYZE исполняет UPDATE, поэтому завершаем опыт откатом. Прочитав parcel, ты увидишь исходные значения. Но работа уже создала записи WAL, и указатель журнала назад не сдвинется. Оценка по плану относится к выполнению оператора, а расстояние между метками охватывает весь интервал работы кластера.",
     "$ psql -c 'TABLE marker'\n$ psql -c 'BEGIN; EXPLAIN (ANALYZE, WAL) UPDATE parcel SET note=upper(note); ROLLBACK;'")
    ],
    "SELECT pg_current_wal_insert_lsn() AS inserted,\n       pg_current_wal_lsn() AS written,\n       pg_current_wal_flush_lsn() AS flushed;",
    ("Три функции показывают текущее состояние работающего сервера. На спокойном стенде все позиции могут совпасть. Во время записи каждая функция читает своё значение в момент вызова, так что три колонки не образуют одновременного снимка.",
     "Разность позиций равна размеру новых строк?", "Нет. Учитываются служебные записи, индексные изменения и иногда полные образы страниц."),
    ("После импорта вырос объём WAL","В таблицу добавили 10 МБ строк, а журнал вырос заметно сильнее. С чего начать?",
     "Сравни две одинаковые загрузки по EXPLAIN (ANALYZE, WAL) на отдельном стенде. Обрати внимание на индексы и число полных образов страниц. Не отключай защиту данных ради красивой цифры."),journal)

sql("bytes","Расстояние между метками",
    "Из marker верни одно число — разницу finish минус start в байтах. При отсутствии любой из двух меток верни одну строку с NULL. Посторонние метки игнорируй.",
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
    "Выведи в алфавитном порядке только label меток, позиция которых не дальше текущей локальной границы flush включительно. Учитывай все имена. Не меняй данные.",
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

receipt_log = """CREATE TABLE deliveries(id int PRIMARY KEY, label text NOT NULL);
INSERT INTO deliveries VALUES(1,'before');"""

lesson(140,"Восстановление до ошибочного удаления",
    "Собери физическую копию и восстанови второй кластер до выбранной точки журнала.",
    ("Заказа ещё нет в утренней копии",
     "В 9 часов закончилась резервная копия. В 10 появился заказ 2. В 11 оператор удалил его, а в 12 уже приняли заказ 3. Если просто вернуть утренние данные, исчезнут оба новых заказа.",
     "09:00   в копии есть 1\n10:00   добавили 2\n10:30   точка before_cleanup\n11:00   удалили 2\n12:00   добавили 3",
     "Чтобы увидеть заказ 2, восстановим копию отдельно и применим WAL до точки before_cleanup. Этот подход называют восстановлением на момент времени, или PITR.",
     "Найдём ли мы заказ 3 во втором кластере при остановке в 10:30?", "Нет", "Да",
     "Заказ 3 появится позже. Исходный сервер нужен, чтобы сохранить последующие корректные изменения."),
    [
    ("Почему одной утренней копии мало","Открыв архив pg_dump, можно выбрать таблицу для загрузки. У физической копии другая единица восстановления — весь кластер PostgreSQL со всеми его базами. Утром pg_basebackup скопировал файлы работающего сервера. Пока шло копирование, страницы продолжали меняться. Для приведения их в согласованное состояние нужен журнал WAL за время копирования. Чтобы добраться до заказа, появившегося уже после этого, нужны и более поздние записи."),
    ("Что должен получить первый скрипт","Проверка передаёт в DEST новый путь. Для pg_basebackup укажи каталог через -D и значение переменной в двойных кавычках. Обычный формат файлов -Fp используется по умолчанию. С параметром -X stream утилита параллельно получает необходимый для копии WAL через второе соединение репликации. Параметр -c fast просит выполнить начальную контрольную точку быстро. На большом сервере это может вызвать всплеск записи на диск. Проверка сверит манифест через pg_verifybackup и идентификатор исходного кластера через pg_controldata."),
    ("Как найти момент между продажей и удалением","Перед удалением администратор вызвал pg_create_restore_point с именем before_cleanup. Это закладка в журнале. Создавать её заново поздно. Для второго задания стенд уже сохранил нужные сегменты WAL в /tmp/lesson-wal. Нужна непрерывная цепочка от базовой копии до метки. Если потерялся промежуточный сегмент, одной записи с именем цели недостаточно. В рабочей системе архивирование настраивают заранее и сохраняют журнал отдельно от сервера."),
    ("Что будет читать второй сервер","При проверке PGDATA указывает на свежую копию, ARCHIVE — на каталог журнала. Только в каталоге копии создай пустой файл recovery.signal через touch. В postgresql.auto.conf допиши параметры через >>, сохраняя прежние строки. restore_command доставляет очередной файл, recovery_target_name указывает точку остановки, recovery_target_action со значением promote разрешает самостоятельную работу по достижении цели. Проверка сама запускает копию на порту 5541."),
    ("Что считать успешным восстановлением","Проверь мысленно оба набора. На исходном сервере остались 1 и 3. На восстановленном нужны 1 и 2. Заменив один сервер другим, потеряем поздний заказ 3. Для возврата заказа 2 сначала сверяют связанные данные и согласуют перенос. При планировании аварийного восстановления также задают, за какой период допустима потеря данных (RPO) и за какое время нужно вернуть сервис в работу (RTO). Проверка файлов не отвечает на эти вопросы. Нужен замер всего восстановления вплоть до проверки приложения.",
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
    "В pipeline.sh запусти pg_basebackup. Каталог назначения передан в переменной DEST. Нужен обычный файловый формат с манифестом и необходимым WAL. Попроси быстрый checkpoint для небольшого стенда. Подключение уже настроено.",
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
    "В pipeline.sh подготовь уже развёрнутую копию в PGDATA. Создай recovery.signal. Допиши в postgresql.auto.conf команду копирования архивного файла из ARCHIVE, цель before_cleanup и действие promote. Сервер запустит проверка. Исходная база должна сохранить заказы 1 и 3, копия — 1 и 2.",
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
