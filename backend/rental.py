"""One case study, independent PostgreSQL fixtures for each step."""
from functools import partial
from .spec import chapter, modules, task, write


lesson = partial(chapter, subject="Проектирование БД", env="pg")


def lab(slug, title, goal, note, hint, source, extra, answer, projections, rejected=(), allowed=(), *, lesson=None, view_name=None, refresh=None, change_check=None):
    # Each projection describes the expected rows before the learner changes anything.
    # The second run adds an unseen case to discourage hard-coded output.
    view = {
        "owner":"conflicts", "frame":"conflicts", "unpack":"items", "empty":"sizes",
        "move":"returns", "split":"roster", "conflict":"collisions",
        "history":"totals", "audit":"errors",
    }.get(slug, view_name)
    views = (view,) if view else ()
    script = f"""python3 - <<'CHECK'
from pathlib import Path
from collections import Counter
import psycopg
sql=Path('migration.sql').read_text()
if not any(line.strip() and not line.lstrip().startswith('--') for line in sql.splitlines()):
    raise SystemExit('Запиши решение в migration.sql')
for variant in ('', {extra!r}):
    with psycopg.connect() as c:
        if variant:
            c.execute(variant)
        original=c.execute('SELECT to_jsonb(i)::text FROM intake i').fetchall()
        expected=[(read, c.execute(query).fetchall()) for read,query in {projections!r}]
        c.execute(sql)
        assert Counter(original)==Counter(c.execute('SELECT to_jsonb(i)::text FROM intake i').fetchall()), 'Сохрани все исходные строки intake'
        for name in {views!r}:
            assert c.execute("SELECT relkind FROM pg_class WHERE oid=%s::regclass",(name,)).fetchone()[0]=='v', 'Создай представление '+name
        for read,rows in expected:
            got=c.execute(read).fetchall()
            missing=Counter(rows)-Counter(got)
            added=Counter(got)-Counter(rows)
            assert not missing and not added, f'{{read}}. Не хватает {{list(missing)[:2]}}. Лишние строки {{list(added)[:2]}}'
        if {refresh!r}:
            c.execute({refresh!r} or "")
            for read,query in {projections!r}:
                assert Counter(c.execute(read).fetchall())==Counter(c.execute(query).fetchall()), 'После изменения исходных данных представление даёт неверный результат'
        scenario={change_check!r}
        if scenario:
            update,read,reference=scenario
            expected_rows=Counter(c.execute(reference).fetchall())
            with c.transaction(force_rollback=True):
                c.execute(update)
                assert Counter(c.execute(read).fetchall())==expected_rows, 'Проверь результат после '+update
        for change in {allowed!r}:
            try:
                with c.transaction(force_rollback=True):
                    c.execute(change)
                    c.execute("SET CONSTRAINTS ALL IMMEDIATE")
            except psycopg.Error as error:
                raise AssertionError('База должна разрешить '+change) from error
        for change in {rejected!r}:
            try:
                with c.transaction(force_rollback=True):
                    c.execute(change)
                    c.execute("SET CONSTRAINTS ALL IMMEDIATE")
            except psycopg.IntegrityError:
                continue
            raise AssertionError('База пропустила нарушение правила. Проверь '+change)
        c.rollback()
CHECK"""
    task(slug,title,goal,note,hint,answer,script,
         setup=write("intake.sql",source)+"\npsql -X -v ON_ERROR_STOP=1 -f intake.sql",
         lesson=lesson, file="migration.sql",starter="-- Сохрани intake. Напиши SQL без BEGIN и COMMIT.\n")
    target = modules[-1] if lesson is None else lesson
    collection = "assessments" if slug in ("entry", "exam") else "items"
    target[collection][-1]["inputSchema"] = source


lesson(106, "Как читать требования к данным",
    "Отдели правила проката от случайных совпадений в выгрузке.",
    ("Определитель", "В новой выгрузке повторился клиент.", "(rental, client)\n(41, 5), (42, 5)", "Проверяем только правило rental → client."),
    ("Есть ли здесь нарушение?", "Нет", "Да", "Разным договорам разрешено иметь одного клиента. Нарушение требует одинакового номера договора и разных клиентов."),
    ("""WITH sheet(receipt, cashier) AS (
  VALUES (71, 'Лена'), (71, 'Лена'), (72, 'Тимур'), (72, 'Инна')
)
SELECT receipt, count(*) AS lines,
       count(DISTINCT cashier) AS people
FROM sheet GROUP BY receipt ORDER BY receipt;""",
     "Договоримся, что у чека один кассир. У чеков 71 и 72 по две строки. У первого один кассир, у второго два. Нарушение выдаёт число разных кассиров. Если после GROUP BY добавить HAVING count(DISTINCT cashier) > 1, останется только чек 72. Блок WITH даёт имя учебным строкам на время запроса. Вставь пример целиком в psql."),
    [
    ("Единица учёта", "В intake одна строка фиксирует выдачу одного велосипеда по договору. Номер договора rental может встречаться несколько раз. Условие «у договора один клиент» относится ко всем его строкам вместе. Проверка уникальности rental запретила бы выдавать по договору два велосипеда. Проверка уникальности пары (rental, client) тоже не годится. Она запретит две позиции одного клиента и разрешит двух разных."),
    ("Уровни модели", "Концептуальная модель описывает участников и связи. Клиент заключает договор, по договору выдают велосипеды. Логическая модель уточняет состав строки и ключи. Для связи договора с велосипедами нужна позиция выдачи. На физическом уровне выбирают типы PostgreSQL, ограничения, индексы. Начинать с типов преждевременно. Целое число одинаково подходит для номера договора и номера позиции, но правила уникальности у них разные."),
    ("Функциональная зависимость", "Запись rental → client означает следующее правило. Если две строки совпадают по rental, они обязаны совпадать и по client. Обратная зависимость отсюда не следует. Один человек может оформить несколько договоров. Стрелка описывает однозначность значения. Она не требует вычислять номер клиента из цифр договора."),
    ("Контрпример и причина ошибки", "Две строки с разными client для одного rental опровергают зависимость в выгрузке. По ним нельзя определить, какая запись правильная. Сверь исходные договоры или уточни, уникальна ли нумерация во всех филиалах. Если нарушений нет, это говорит только об исследованных строках. Гарантию на будущие записи дают согласованное правило и ограничения схемы."),
    ("Проверка в PostgreSQL", "В psql посмотри SELECT * FROM intake ORDER BY rental, bike; затем сравни COUNT(*) и COUNT(DISTINCT client) по договорам. Первый считает позиции, второй — разные ненулевые номера клиентов. В этом задании пропусков нет. Для отбора конфликтующих групп служит HAVING. В migration.sql определи представление через CREATE VIEW … AS SELECT … . Представление сохраняет запрос и при чтении использует актуальные данные. В результат включи только требуемый идентификатор."),
    ],
    ("Почему имя модели не годится для поиска конкретного велосипеда?", "Несколько велосипедов могут быть одной модели. Нужен идентификатор экземпляра."),
    ("Один номер у двух рам", "В филиалах есть свои велосипеды № 8. Сломалось правило уникальности?", "Если номер выдаётся внутри филиала, сравнивай пару «филиал, номер». Если велосипед переезжает, отдельно уточни, какой идентификатор остаётся с ним."))

source="""CREATE TABLE intake(
  rental int, client int, bike int, model text
);
INSERT INTO intake VALUES
 (31,7,8,'City'), (31,7,3,'Road'),
 (32,9,8,'City'), (32,7,6,'Road'),
 (33,9,3,'Tour');"""
extra="INSERT INTO intake VALUES (34,9,5,'Mini'),(34,7,3,'Road'),(35,9,5,'City')"
for slug,title,key,value in [
    ("owner","Два клиента в одном договоре","rental","client"),
    ("frame","Две модели одной рамы","bike","model"),
]:
    query=f"SELECT {key} FROM intake GROUP BY {key} HAVING count(DISTINCT {value}) > 1"
    lab(slug,title,{
        "owner": "Создай представление conflicts(rental) по intake. Один договор rental должен принадлежать одному клиенту client независимо от числа велосипедов. Выведи один раз номер каждого договора, для которого указано несколько разных клиентов. Пропусков нет.\nПример\nДля пар (rental,client) со значениями (41,5), (41,5), (42,5), (42,6) результат содержит только 42.",
        "frame": "Создай представление conflicts(bike) по intake. Один номер рамы bike должен определять одну модель model во всех договорах. Верни номер каждой рамы с несколькими разными моделями ровно один раз. Пропусков нет.\nПример\nДля пар (bike,model) со значениями (8,'City'), (8,'Road'), (3,'City'), (3,'City') результат содержит только 8.",
    }[slug],
        f"Если у одного {key} три записи с одним {value}, противоречия нет.",
        f"Сгруппируй по {key} и сравни число разных {value} с единицей.",source,extra,
        "CREATE VIEW conflicts AS\n"+query+";", [(f"SELECT {key} FROM conflicts",query)],
        refresh="INSERT INTO intake VALUES(81,1,71,'A'),(81,2,71,'B'),(82,1,72,'C'),(82,1,72,'C')")


lesson(107,"Первая нормальная форма и повторяющиеся группы",
    "Разверни перечень велосипедов в отдельные позиции и сохрани пустые заявки.",
    ("Пустой массив", "В двух заявках содержится разное число позиций.", "71 · {4,9}\n72 · {}", "Используется LEFT JOIN LATERAL с unnest и условием ON true."),
    ("Сколько строк вернёт соединение до группировки?", "3", "2", "Для 71 получатся две строки. Для 72 сохранится одна строка с NULL на месте номера рамы."),
    ("""WITH parcels(id, labels) AS (
  VALUES (11, ARRAY['хрупкое','стекло']), (12, ARRAY[]::text[])
)
SELECT p.id, v.label
FROM parcels p CROSS JOIN LATERAL unnest(p.labels) AS v(label)
ORDER BY p.id, v.label;""",
     "У посылки 11 две наклейки, поэтому она даст две строки. Посылка 12 не даст ни одной. unnest превращает элементы массива в строки, а запись v(label) даёт имя таблице результата и её колонке. LATERAL показывает, что справа используется массив именно текущей посылки. Для функции в FROM это слово можно опустить."),
    [
    ("Список и отдельная позиция", "В исходной таблице intake одна строка хранит заявку. Поле bikes содержит массив номеров велосипедов. Когда у каждого велосипеда есть собственная дата возврата или ссылка на справочник, единицей учёта становится отдельная позиция. Для неё нужны номер заявки и номер велосипеда. Повторяющиеся столбцы bike_1, bike_2 задали бы произвольный предел и потребовали бы проверять все столбцы при каждом поиске."),
    ("Атомарность значения", "В классической реляционной модели для одного атрибута выбирают одно значение рассматриваемого домена. Строка адреса может быть самостоятельным значением для печати. Если система отдельно проверяет город, ему нужен собственный атрибут. PostgreSQL поддерживает массивы как тип данных. Само наличие массива не объясняет, удачна ли схема. В прокате требуется независимо ссылаться на каждую раму и исключать повтор рамы в одной заявке."),
    ("Разворачивание массива", "Функция unnest разворачивает массив в набор строк. CROSS JOIN LATERAL позволяет использовать массив текущей заявки в правой части соединения. Для пустого массива функция вернёт ноль строк, и заявка исчезнет из результата. Для отчёта обо всех заявках можно получить размер напрямую через cardinality(bikes) либо сохранить родителя с помощью LEFT JOIN LATERAL … ON true и посчитать заполненные номера через COUNT(bike). COUNT(*) в этом случае даст лишнюю единицу."),
    ("Порядок и повторы", "В рабочей таблице проката рама входит в заявку один раз. В исходной выгрузке возможны повторы, и в обоих заданиях на чтение массива их нужно сохранить. В маршруте одна остановка может быть первой и последней. Ключ из номера маршрута и номера остановки запретил бы такой повтор. Здесь нужен номер позиции. В PostgreSQL вариант unnest с WITH ORDINALITY добавляет порядковый номер с единицы. При чтении укажи ORDER BY по этому номеру, если порядок важен."),
    ],
    ("Почему нельзя просто завести десять полей для велосипедов?", "Появится искусственный предел, а одну и ту же проверку ссылки придётся повторять для каждого поля."),
    ("В выгрузке встречается велосипед 18", "При поиске велосипеда 8 нашлись заявки с номером 18. Откуда ошибка?", "Поиск подстроки не учитывает границы номера. В таблице позиций проверяют равенство одного числового значения."))
source="""CREATE TABLE intake(rental int PRIMARY KEY, bikes int[] NOT NULL);
INSERT INTO intake VALUES
 (51,'{8,3,5}'), (52,'{}'), (53,'{8}');"""
extra="INSERT INTO intake VALUES (54,'{18,7,18}'),(55,'{}')"
lab("unpack","Список позиций","Создай представление items(rental,bike) по intake(rental,bikes). Каждому элементу массива bikes соответствует отдельная строка с номером заявки и номером велосипеда. Сохрани повторы. Пустой массив даёт ноль строк. Порядок строк не проверяется.\nПример\nДля (54,'{18,7,18}') нужны (54,18), (54,7), (54,18). Для (55,'{}') строк нет.",
    "Велосипед 8 принадлежит двум разным заявкам. Сохрани оба вхождения.","Используй unnest с именем столбца bike.",source,extra,
    "CREATE VIEW items AS SELECT rental, unnest(bikes) AS bike FROM intake;",
    [("SELECT rental,bike FROM items","SELECT rental,unnest(bikes) FROM intake")],
    refresh="INSERT INTO intake VALUES(85,'{7,7,9}')")
lab("empty","Ни одна заявка не исчезла","Создай представление sizes(rental,qty) по intake(rental,bikes). Верни ровно одну строку на заявку. В qty запиши число элементов массива bikes с учётом повторов. Для пустого массива верни ноль.\nПример\nДля (54,'{18,7,18}') и (55,'{}') результат равен (54,3) и (55,0).",
    "При LEFT JOIN пустая заявка сохраняется, но значение bike равно NULL. COUNT(*) сосчитает и эту строку.",
    "Посчитай только непустые номера или воспользуйся cardinality(bikes).",source,extra,
    """CREATE VIEW sizes AS
SELECT rental, count(bike) AS qty
FROM intake LEFT JOIN LATERAL unnest(bikes) AS b(bike) ON true
GROUP BY rental;""",[("SELECT rental,qty FROM sizes","SELECT rental,cardinality(bikes) FROM intake")],
    refresh="INSERT INTO intake VALUES(85,'{}'),(86,'{7,7}')")


lesson(108,"Вторая нормальная форма и составной ключ",
    "Разберись, почему после ремонта один велосипед внезапно получил два названия.",
    ("Выбор ключа", "В каждой выдаче рама встречается один раз. В разных выдачах одна рама может иметь разные цены.", "(71, 5, 90)\n(72, 5, 90)", "В этой выборке обе цены совпали."),
    ("Следует ли из условий зависимость bike → fee?", "Нет", "Да", "Условия допускают третью выдачу той же рамы по другой цене. Совпадение в выборке не создаёт правила."),
    ("""CREATE TEMP TABLE flight_names (
  num int PRIMARY KEY,
  destination text NOT NULL
);
INSERT INTO flight_names (num, destination)
SELECT DISTINCT num, destination
FROM (VALUES (17,'Омск'), (17,'Омск'), (22,'Омск'))
  AS timetable(num,destination);
SELECT * FROM flight_names ORDER BY num;""",
     "Для упражнения направление закреплено за номером рейса. В справочнике появятся две строки. DISTINCT убирает повтор одной пары, а рейсы 17 и 22 останутся разными. Если в источнике у номера 17 окажутся разные направления, останутся две пары и первичный ключ отклонит вставку. Сначала нужно выяснить причину расхождения. Временная таблица здесь нужна только для пробы в psql."),
    [
    ("Доказательство минимальности", "Для пары (rental, bike) известна плата fee. Это правило проката, по которому одна рама включается в договор только один раз. В договоре 51 две рамы с разной платой, поэтому одного rental недостаточно. Рама 8 встречается в договорах 51 и 53, поэтому одного bike тоже недостаточно. Пара определяет всю строку, а ни одно собственное подмножество пары этого не делает."),
    ("Частичная зависимость", "Текущая модель определяется номером рамы. Из bike → model следует, что для получения model в ключе (rental, bike) поле rental избыточно. Для согласованной платы это неверно. Нельзя определить её только по раме или только по договору. Вторая нормальная форма исключает такие частичные зависимости для атрибутов, не входящих ни в один потенциальный ключ."),
    ("Аномалии изменения", "Если исправить City на Urban только в договоре 53, один велосипед получит два текущих названия. Если удалить все выдачи рамы 8, исчезнет и информация о модели. Новую раму до первой выдачи в исходную таблицу тоже нельзя внести без вымышленного договора. Все три проблемы возникают потому, что существование велосипеда ошибочно связано с существованием позиции."),
    ("Искусственный идентификатор", "Добавление столбца id меняет способ обращения к строке. Бизнес-правило уникальности (rental, bike) сохраняется, и пара остаётся потенциальным ключом. Зависимость bike → model тоже сохраняется. Если убрать ограничение на пару, база начнёт принимать дубли. Это ослабит проверку исходного правила и не устранит повтор названия."),
    ("Создание и сверка", "Объяви ограничения через CREATE TABLE. Команда CREATE TABLE AS SELECT не копирует ключи исходной таблицы. Сначала загрузи уникальные пары bike и model в справочник, затем позиции через INSERT INTO … SELECT. Если одной раме приписаны разные модели, DISTINCT оставит обе пары и первичный ключ отклонит загрузку. Разреши конфликт в источнике до миграции. Сверь восстановленные через JOIN строки по всем четырём полям."),
    ],
    ("Когда цена действительно зависит только от велосипеда?", "Если хранится только один текущий тариф на раму. Сумма, уже зафиксированная при продаже, имеет другой смысл."),
    ("Убрали последнюю выдачу", "Оператор удалил ошибочную заявку, и рама пропала из каталога. Какой факт потеряли?", "Существование рамы независимо от аренды. Каталог должен уметь хранить даже велосипед без единой выдачи."))
source="""CREATE TABLE intake(
 rental int, bike int, model text, fee int,
 PRIMARY KEY(rental,bike)
);
INSERT INTO intake VALUES
 (51,8,'City',120), (51,3,'Road',200), (53,8,'City',150);"""
extra="INSERT INTO intake VALUES (57,12,'City',0),(57,3,'Road',170)"
frames="""CREATE TABLE frames(bike int PRIMARY KEY, model text NOT NULL);
INSERT INTO frames SELECT DISTINCT bike,model FROM intake;"""
frame_rows=("SELECT bike,model FROM frames","SELECT DISTINCT bike,model FROM intake")
frame_bad=["INSERT INTO frames VALUES(8,'Tour')","INSERT INTO frames VALUES(19,NULL)","INSERT INTO frames VALUES(NULL,'City')"]
lab("frames","Справочник велосипедов","Перенеси из intake в новую таблицу frames(bike int,model text) по одной строке на номер рамы. Первичный ключ bike определяет обязательную модель model. Одна модель может встречаться у разных рам. Исходные выдачи сохрани.\nПример\nРама 8 модели City в заявках 51 и 53 даёт одну строку (8,'City'). Добавление (19,'City') допустимо.",
    "Учитывай и велосипед, который выдавали много раз.","До вставки убери повторы пары.",source,extra,frames,[frame_rows],frame_bad,["INSERT INTO frames VALUES(19,'City')"])
lab("parts","Разделить выдачи и рамы","Создай и заполни из intake справочник frames(bike int PRIMARY KEY,model text NOT NULL) и позиции parts(rental int,bike int,fee int). Первичный ключ позиции (rental,bike). Задай внешний ключ на frames(bike), запрети удалять используемые рамы. Сохрани стоимость каждой выдачи fee, включая нулевую. NULL и отрицательные суммы запрещены. Сохрани intake.\nПример\nРама 8 встречается в frames один раз. В parts нужны обе выдачи (51,8,120) и (53,8,150).",
    "В новом стенде справочник нужно создать заново. Цена должна сохраниться у каждой выдачи.","Создай frames перед parts, свяжи номера через REFERENCES.",source,extra,
    frames+"""
CREATE TABLE parts(
 rental int, bike int REFERENCES frames(bike),
 fee int NOT NULL CHECK(fee>=0), PRIMARY KEY(rental,bike)
);
INSERT INTO parts SELECT rental,bike,fee FROM intake;""",
    [frame_rows,("SELECT rental,bike,fee FROM parts","SELECT rental,bike,fee FROM intake"),
     ("SELECT rental,bike,model,fee FROM parts JOIN frames USING(bike)","SELECT * FROM intake")],
    frame_bad+["INSERT INTO parts VALUES(51,8,90)","INSERT INTO parts VALUES(77,99,10)","INSERT INTO parts VALUES(77,8,-1)","INSERT INTO parts VALUES(77,8,NULL)","DELETE FROM frames WHERE bike=8","INSERT INTO parts VALUES(NULL,8,7)","INSERT INTO parts VALUES(77,NULL,7)"],
    ["INSERT INTO parts VALUES(77,8,0)"])


lesson(109,"Третья нормальная форма и цепочки зависимостей",
    "Пойми, почему у одного пункта выдачи могут оказаться разные адреса.",
    ("Адрес на дату договора", "Задача изменилась. При печати нужна точная копия подписанного договора.", "Договор 81 · Мира\nСегодня пункт находится на Лесной", "В справочнике хранится только текущий адрес."),
    ("Хватит ли номера пункта и текущего справочника?", "Нет", "Да", "Прошлый адрес утрачен. Требуется сохранённое значение либо история, позволяющая определить адрес на нужную дату."),
    ("""WITH staff(person, office) AS (VALUES (1, 7), (2, 7)),
     offices(office, street) AS (VALUES (7, 'Мира'))
SELECT s.person, o.street
FROM staff s JOIN offices o ON o.office = s.office
ORDER BY s.person;""",
     "Оба сотрудника работают в офисе 7. Поменяй в примере улицу на Лесную и выполни запрос ещё раз. Одно новое значение видно в двух строках. Если бы мы записали улицу в каждой карточке сотрудника, пришлось бы искать все карточки этого офиса."),
    [
    ("Транзитивная зависимость", "Каждый договор связан с одним пунктом, а каждый пункт имеет один текущий адрес. Из rental → hub и hub → address следует rental → address. Такой вывод через промежуточный атрибут называют транзитивностью. В таблице договоров простой ключ, поэтому здесь нет зависимости от его части. При этом один и тот же адрес всё равно приходится менять во многих строках."),
    ("Критерий третьей нормальной формы", "Для каждой нетривиальной зависимости X → A проверь два условия. Определяет ли X всю строку, то есть является ли суперключом? Входит ли A хотя бы в один потенциальный ключ? Для 3НФ достаточно одного положительного ответа на каждую зависимость. В hub → address оба ответа отрицательны. В пункте есть несколько договоров, а единственный потенциальный ключ исходной таблицы — rental."),
    ("Проверка после разделения", "В deals номер договора определяет пункт. В hubs номер пункта определяет адрес. В обеих зависимостях слева теперь ключ своей таблицы. Первичный ключ hubs не допускает двух адресов одного пункта. Обязательная внешняя ссылка deals исключает договор без пункта. Совместно эти ограничения дают ровно одну подходящую строку справочника при соединении."),
    ("Переезд пункта", "До изменения восстанови все поля через JOIN и сравни их с intake. Затем обнови адрес по номеру пункта 4. Представление returns должно показать Набережную для договоров 61 и 62, а для 63 сохранить Парк. Исходная выгрузка остаётся неизменной. После переезда полное равенство с ней означало бы, что обновление не отразилось в отчёте."),
    ("Текущий и исторический адрес", "Выбор справочника следует из смысла поля. Для инструкции по возврату нужен текущий адрес. Для копии подписанного договора может потребоваться текст на момент подписания. Тогда из одного номера пункта нельзя вывести исторический адрес без даты или версии. Такое изменение требований меняет и набор функциональных зависимостей."),
    ],
    ("Почему не стоит делать address уникальным?", "У двух пунктов могут быть общие координаты или здание. Уникальность адреса требует отдельного правила."),
    ("Исчезли две заявки", "После JOIN стало меньше строк. Как их найти?", "Начни с договоров. Сделай LEFT JOIN со справочником и отфильтруй строки, у которых ключ правой таблицы оказался NULL. Это договоры без соответствующего пункта."))
source="""CREATE TABLE intake(rental int PRIMARY KEY, hub int, address text);
INSERT INTO intake VALUES
 (61,4,'Лесная'), (62,4,'Лесная'), (63,5,'Парк');"""
extra="INSERT INTO intake VALUES(65,7,'Парк'),(66,4,'Лесная')"
split="""CREATE TABLE hubs(hub int PRIMARY KEY, address text NOT NULL);
INSERT INTO hubs SELECT DISTINCT hub,address FROM intake;
CREATE TABLE deals(rental int PRIMARY KEY, hub int NOT NULL REFERENCES hubs(hub));
INSERT INTO deals SELECT rental,hub FROM intake;"""
lab("hubs","Миграция договоров","Из intake перенеси пункты в hubs(hub int,address text), договоры в deals(rental int,hub int). В каждой таблице первое поле является первичным ключом, второе обязательно. Разреши одинаковые адреса разным пунктам. Свяжи deals.hub с hubs.hub внешним ключом и запрети удаление используемых пунктов. Сохрани intake.\nПример\nДоговоры 61 и 62 дают две строки (61,4), (62,4) в deals и одну запись (4,'Лесная') в hubs.",
    "Пункт с тем же адресом может иметь другой номер.","Сначала добавь уникальные пары hub и address, затем перенеси договоры.",source,extra,split,
    [("SELECT hub,address FROM hubs","SELECT DISTINCT hub,address FROM intake"),("SELECT rental,hub FROM deals","SELECT rental,hub FROM intake")],
    ["INSERT INTO hubs VALUES(4,'Парк')","INSERT INTO hubs VALUES(11,NULL)","INSERT INTO deals VALUES(61,5)","INSERT INTO deals VALUES(77,NULL)","INSERT INTO deals VALUES(77,17)","DELETE FROM hubs WHERE hub=4"],
    ["INSERT INTO hubs VALUES(11,'Парк')","INSERT INTO deals VALUES(77,4)"])
lab("move","Проверить переезд","Перенеси intake в hubs(hub int PRIMARY KEY,address text NOT NULL) и deals(rental int PRIMARY KEY,hub int NOT NULL REFERENCES hubs). Разные пункты могут иметь одинаковый адрес. Удалять используемые пункты нельзя. Измени адрес только пункта 4 на «Набережная». Создай представление returns(rental,address), которое при каждом чтении возвращает текущий адрес для каждого договора. Сохрани intake без изменений.\nПример\nПосле переезда договоры 61 и 62 показывают «Набережная», договор 63 показывает «Парк». Если пункт 4 переедет снова, оба связанных договора должны сразу показать новый адрес.",
    "Пользователь открывает договор после переезда. JOIN должен получать актуальное значение.","Выполни UPDATE hubs SET address='Набережная' WHERE hub=4.",source,extra,
    split+"""
CREATE VIEW returns AS SELECT rental,address FROM deals JOIN hubs USING(hub);
UPDATE hubs SET address='Набережная' WHERE hub=4;""",
    [("SELECT hub,address FROM hubs","SELECT DISTINCT hub,CASE WHEN hub=4 THEN 'Набережная' ELSE address END FROM intake"),
     ("SELECT rental,hub FROM deals","SELECT rental,hub FROM intake"),
     ("SELECT rental,address FROM returns","SELECT rental,CASE WHEN hub=4 THEN 'Набережная' ELSE address END FROM intake")],
    ["INSERT INTO deals VALUES(75,99)","DELETE FROM hubs WHERE hub=4","INSERT INTO hubs VALUES(11,NULL)","INSERT INTO deals VALUES(75,NULL)","INSERT INTO deals VALUES(61,5)","INSERT INTO hubs VALUES(4,'Парк')"],
    ["INSERT INTO hubs VALUES(11,'Парк')","INSERT INTO deals VALUES(75,4)"],
    change_check=("UPDATE hubs SET address='Садовая' WHERE hub=4",
                  "SELECT rental,address FROM returns",
                  "SELECT rental,CASE WHEN hub=4 THEN 'Садовая' ELSE address END FROM intake"))


lesson(110,"Нормальная форма Бойса — Кодда",
    "Разбери случай, когда 3НФ выполнена, но повторяющееся правило всё ещё можно нарушить.",
    ("Сохранение зависимостей", "Два мастера имеют одну специализацию. В jobs уникальна пара рамы и мастера.", "skills · (A, wheel), (B, wheel)\njobs · (5, A), (5, B)", "Внешние ссылки корректны."),
    ("Нарушена ли зависимость (bike, skill) → mechanic?", "Да", "Нет", "После соединения у пары (5, wheel) два разных мастера. Ключи отдельных таблиц этого не исключают."),
    ("""WITH tutors(mentor, topic) AS (
  VALUES ('Лена','SQL'), ('Илья','Go')
), lessons(team, mentor) AS (
  VALUES (1,'Лена'), (2,'Лена'), (1,'Илья')
)
SELECT team, topic, mentor
FROM lessons JOIN tutors USING (mentor)
ORDER BY team, topic;""",
     "У Лены две группы, а у первой группы два предмета. Результат содержит три назначения. USING (mentor) требует совпадения одноимённых полей двух таблиц. У каждого преподавателя один предмет, поэтому один урок при соединении не размножается."),
    [
    ("Два потенциальных ключа", "По условиям каждый мастер выполняет один вид работ, значит mechanic → skill. Для каждой рамы по конкретному виду работ назначают максимум одного мастера, значит (bike, skill) → mechanic. Первая зависимость позволяет восстановить строку и по паре (bike, mechanic). Обе пары минимальны. Рама допускает несколько работ, а работа и мастер могут встречаться у разных рам."),
    ("Замыкание множества атрибутов", "Замыкание X — все атрибуты, которые следуют из X и заданных зависимостей. Начни с самого X. Если известны все поля левой части зависимости, допиши поля правой. Повторяй до тех пор, пока множество перестанет расти. Для mechanic получится {mechanic, skill}. Рама не выводится. Для (bike, skill) сразу добавится mechanic, и множество охватит всю строку."),
    ("Отличие BCNF от 3НФ", "В зависимости mechanic → skill определитель mechanic не является суперключом. Этого достаточно для нарушения BCNF. При проверке 3НФ можно учесть правую часть. Поле skill входит в потенциальный ключ (bike, skill). В этой схеме каждый атрибут входит хотя бы в один потенциальный ключ, поэтому 3НФ выполнена."),
    ("Соединение без потерь", "Разложим исходную таблицу на skills(mechanic, skill) и jobs(bike, mechanic). Их пересечение состоит из mechanic. Он определяет все поля skills. Поэтому при обратном JOIN каждая исходная пара из jobs получит ровно ту специализацию, которая была в источнике. Для исходных данных, удовлетворяющих правилам, посторонние комбинации не появятся."),
    ("Сохранение зависимостей", "После разделения локально проверяется только правило одного вида работ на мастера. Для проверки одного мастера на пару (bike, skill) нужны данные обеих таблиц. Отчёт о конфликтах группирует строки по раме и работе и считает разных мастеров. Повтор одной записи не доказывает конфликт. Отчёт обнаруживает уже записанное нарушение и сам по себе не предотвращает параллельные назначения."),
    ],
    ("Зачем рассматривать 3НФ, когда есть более строгая BCNF?", "Иногда важно сохранить возможность проверять исходные зависимости в отдельных таблицах. Отсутствие потерь при JOIN и сохранение зависимостей — разные свойства."),
    ("Мастер прошёл обучение", "Теперь Лев может чинить и тормоза, и колёса. Осталась ли верна старая модель?", "Зависимость mechanic → skill исчезла. Придётся отдельно хранить квалификации и указывать конкретный вид работы в назначении."))
source="""CREATE TABLE intake(bike int, skill text, mechanic text);
INSERT INTO intake VALUES
 (8,'brake','L'),(3,'brake','L'),(8,'wheel','M');"""
extra="INSERT INTO intake VALUES(9,'brake','N'),(9,'wheel','M')"
lab("split","Собрать назначения обратно","Раздели intake(bike,skill,mechanic) на skills(mechanic text PRIMARY KEY,skill text NOT NULL) и jobs(bike int,mechanic text) с первичным ключом (bike,mechanic). Перенеси квалификацию каждого мастера один раз и все назначения. Задай внешний ключ на skills(mechanic) и запрети удаление занятого мастера. Создай представление roster(bike,skill,mechanic), восстанавливающее исходные строки по новым таблицам. Сохрани intake.\nПример\nСтроки (8,'brake','L') и (3,'brake','L') дают одну квалификацию ('L','brake') и два назначения (8,'L'), (3,'L').",
    "Один мастер может выполнять работы на разных рамах.","Выбери уникальные пары для справочника мастеров.",source,extra,
    """CREATE TABLE skills(mechanic text PRIMARY KEY, skill text NOT NULL);
INSERT INTO skills SELECT DISTINCT mechanic,skill FROM intake;
CREATE TABLE jobs(bike int, mechanic text REFERENCES skills, PRIMARY KEY(bike,mechanic));
INSERT INTO jobs SELECT bike,mechanic FROM intake;
CREATE VIEW roster AS SELECT bike,skill,mechanic FROM jobs JOIN skills USING(mechanic);""",
    [("SELECT mechanic,skill FROM skills","SELECT DISTINCT mechanic,skill FROM intake"),
     ("SELECT bike,mechanic FROM jobs","SELECT bike,mechanic FROM intake"),
     ("SELECT bike,skill,mechanic FROM roster","SELECT * FROM intake")],
    ["INSERT INTO skills VALUES('L','wheel')","INSERT INTO jobs VALUES(3,'Z')","INSERT INTO jobs VALUES(3,'L')","DELETE FROM skills WHERE mechanic='L'"])
lab("conflict","Поймать второе назначение","Создай представление collisions(bike,skill) по intake(bike,skill,mechanic). Верни каждую пару рамы и вида работы, на которую назначено больше одного различного мастера. Повтор одинакового назначения сам по себе конфликтом не считается.\nПример\nДва назначения мастера L на (8,'brake') не дают конфликта. Добавление мастера N на ту же работу даёт одну строку (8,'brake').",
    "Две одинаковые записи одного мастера не означают, что пришёл второй.","Сравни число разных mechanic в группе по двум полям.",
    source+"\nINSERT INTO intake VALUES (8,'brake','N'),(3,'brake','L');",
    extra+"; INSERT INTO intake VALUES(9,'wheel','T')",
    """CREATE VIEW collisions AS SELECT bike,skill FROM intake
GROUP BY bike,skill HAVING count(DISTINCT mechanic)>1;""",
    [("SELECT bike,skill FROM collisions","SELECT DISTINCT a.bike,a.skill FROM intake a JOIN intake b USING(bike,skill) WHERE a.mechanic<>b.mechanic")],
    refresh="INSERT INTO intake VALUES(20,'wheel','Q'),(20,'wheel','M')")


lesson(111,"История цен и проверка миграции",
    "Перенеси старые чеки, измени тариф и докажи, что прежние суммы сохранились.",
    ("Сверка по идентификатору", "После переноса число чеков и сумма выручки сохранились.", "Источник · (7, 120), (8, 80)\nКопия · (7, 80), (8, 120)", "Каждая пара содержит номер и сумму чека."),
    ("Сколько номеров попадёт в отчёт об ошибках?", "2", "0", "У каждого номера своя сумма. Обе строки ошибочны, хотя их суммы в совокупности дают 200."),
    ("""WITH sales(receipt, hours, agreed, current_rate) AS (
  VALUES (31, 2, 90, 110), (32, 1, 110, 110)
)
SELECT receipt, hours * agreed AS billed,
       hours * current_rate AS today
FROM sales ORDER BY receipt;""",
     "В первом чеке должны остаться 180 рублей, хотя сегодня те же два часа стоят 220. Второй чек даёт 110 в обоих столбцах. Если проверять только его, ошибку выбора цены не заметить. При переносе сверь хотя бы один чек, у которого ставка успела измениться."),
    [
    ("Момент действия цены", "В intake согласованная ставка agreed относится к конкретному чеку, а current_rate — к текущему предложению для рамы. Изменение прайс-листа должно влиять только на новые договоры. Для пересчёта чека нужна ставка на момент заключения договора. Даже знание сегодняшней цены и длительности проката не позволяет восстановить её однозначно."),
    ("Сохранённые и вычисляемые значения", "В receipts сохраняем согласованную ставку sold и продолжительность hours. Сумму получаем при чтении как hours × sold. Эта формула достаточна при целых часах и отсутствии дополнительных скидок. Нулевая ставка допустима. Пропущенная ставка означает отсутствие данных, и заменять её нулём при сверке нельзя."),
    ("Контроль справочника", "Перед переносом проверь зависимость bike → current_rate по всем строкам источника. У одной рамы могут быть разные agreed, но в этой выгрузке у неё должна быть одна текущая цена. Если в справочник случайно выбрать историческую ставку, получатся несколько строк для одного ключа. Произвольный выбор максимума может скрыть эту ошибку."),
    ("Порядок переноса", "Сначала создай rates с ключом bike и заполни его из текущих ставок. Затем загрузи receipts со ссылкой на rates. Создай представление totals, где сумма зависит от полей чека. Зафиксируй результат чтения, измени тариф рамы 8 на 10 единиц вверх и прочитай totals ещё раз. Все прежние суммы должны совпасть. Отдельно убедись, что сама цена в rates действительно изменилась."),
    ("Сверка двух наборов", "FULL JOIN по id сохраняет несовпавшие строки обеих сторон. Если нет записи справа, чек пропущен. Если нет записи слева, появился лишний чек. Для совпавших номеров сравни суммы с помощью IS DISTINCT FROM. Обычное сравнение через <> при NULL даёт неизвестный результат, и WHERE пропустит ошибку. Равенство общих сумм недостаточно, поскольку две ошибки могут компенсировать друг друга."),
    ],
    ("Достаточно ли вернуться к старому коду после удаления прежних данных?", "Нет. Для отката старому коду нужны читаемые данные. Старую структуру сохраняют до проверки и согласованного окончания перехода."),
    ("В середине дня изменили цену","В один день один велосипед выдавали дважды по разным ставкам. Поможет ли таблица с одной ценой на дату?", "Точности в один день недостаточно. Понадобятся периоды действия с точным временем или цена в самой сделке."))
source="""CREATE TABLE intake(
 id int PRIMARY KEY, bike int, hours int,
 agreed int, current_rate int
);
INSERT INTO intake VALUES
 (1,8,2,120,150),(2,8,1,150,150),(3,3,2,90,90);"""
extra="INSERT INTO intake VALUES(4,3,3,75,90),(5,7,1,0,100)"
lab("history","Повысить тариф и сохранить чеки","Создай rates(bike int PRIMARY KEY,price int) и receipts(id int PRIMARY KEY,bike int,hours int,sold int). Все поля обязательны. Задай ссылку receipts.bike на rates.bike. Из intake перенеси current_rate в price один раз на раму и каждую выдачу с почасовой ставкой agreed в sold. Цены неотрицательны, часы строго положительны. Повысь price только для рамы 8 на 10 рублей. Создай представление totals(id,amount) с суммой каждого чека по согласованной ставке. Сохрани intake.\nПример\nЧек 1 за 2 часа по 120 даёт 240. Текущий тариф рамы 8 меняется со 150 до 160. Чек остаётся на 240.",
    "Каждая запись в intake — отдельная выдача. Ставка current_rate одинакова для одного bike.","Считай hours * sold прямо в представлении.",source,extra,
    """CREATE TABLE rates(bike int PRIMARY KEY, price int NOT NULL CHECK(price>=0));
INSERT INTO rates SELECT DISTINCT bike,current_rate FROM intake;
CREATE TABLE receipts(
 id int PRIMARY KEY, bike int NOT NULL REFERENCES rates,
 hours int NOT NULL CHECK(hours>0), sold int NOT NULL CHECK(sold>=0)
);
INSERT INTO receipts SELECT id,bike,hours,agreed FROM intake;
UPDATE rates SET price=price+10 WHERE bike=8;
CREATE VIEW totals AS SELECT id,hours*sold AS amount FROM receipts;""",
    [("SELECT bike,price FROM rates","SELECT DISTINCT bike,current_rate+CASE WHEN bike=8 THEN 10 ELSE 0 END FROM intake"),
     ("SELECT id,bike,hours,sold FROM receipts","SELECT id,bike,hours,agreed FROM intake"),
     ("SELECT id,amount FROM totals","SELECT id,hours*agreed FROM intake")],
    ["INSERT INTO rates VALUES(8,400)","INSERT INTO receipts VALUES(1,3,2,1)","INSERT INTO rates VALUES(99,-1)","INSERT INTO rates VALUES(99,NULL)","INSERT INTO receipts VALUES(9,8,0,1)","INSERT INTO receipts VALUES(9,8,1,-1)","INSERT INTO receipts VALUES(9,88,1,1)","INSERT INTO receipts VALUES(9,NULL,1,1)","INSERT INTO receipts VALUES(9,8,NULL,1)","INSERT INTO receipts VALUES(9,8,1,NULL)"],
    ["INSERT INTO receipts VALUES(9,8,1,0)","INSERT INTO rates VALUES(99,0)"],
    change_check=("UPDATE receipts SET hours=hours+1",
                  "SELECT id,amount FROM totals","SELECT id,(hours+1)*agreed FROM intake"))
lab("audit","Найти потери при переносе","Сопоставь исходные выдачи intake с exported(id,amount) по номеру чека. Создай представление errors(id). Верни один раз каждый отсутствующий или лишний номер, а также номера с суммой NULL или суммой, отличной от hours × agreed. Верные чеки пропусти.\nПример\nЧек 1 с суммой 240 верен. Для чека 2 нужна сумма 150 вместо 180. Чек 3 отсутствует, номер 8 лишний. На исходных данных ожидаются 2, 3 и 8.",
    "Общая сумма может совпадать, даже если перепутаны суммы двух клиентов.","После FULL JOIN USING(id) общий id доступен для обеих сторон. Проверь отсутствие каждой стороны и различие сумм.",
    source+"""
CREATE TABLE exported(id int PRIMARY KEY, amount int);
INSERT INTO exported VALUES(1,240),(2,180),(8,150);""",
    extra+"; INSERT INTO exported VALUES(4,NULL),(5,0)",
    """CREATE VIEW errors AS
SELECT id FROM intake i FULL JOIN exported e USING(id)
WHERE i.id IS NULL OR e.id IS NULL
   OR e.amount IS DISTINCT FROM i.hours*i.agreed;""",
    [("SELECT id FROM errors","SELECT id FROM ((SELECT id,hours*agreed FROM intake EXCEPT SELECT id,amount FROM exported) UNION ALL (SELECT id,amount FROM exported EXCEPT SELECT id,hours*agreed FROM intake)) x GROUP BY id")],
    refresh="UPDATE exported SET amount=150 WHERE id=2")
