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
                assert Counter(c.execute(read).fetchall())==Counter(c.execute(query).fetchall()), 'После изменения intake представление даёт неверный результат'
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
    ("Кто взял велосипед № 8?",
     "В прокате два клиента по имени Саша. Сотрудник записал оба имени, но вернул залог только одному. Как выяснить, кому именно?",
     "Выдача 31  ·  Саша  ·  клиент 7  ·  велосипед 8\nВыдача 32  ·  Саша  ·  клиент 9  ·  велосипед 3",
     "Имя описывает человека. Номер клиента различает людей. А номер выдачи различает даже две поездки одного человека."),
    ("Что произойдёт, если объявить имя уникальным?", "Второго Сашу нельзя будет зарегистрировать", "У каждого появится свой номер", "Мы навязали прокату правило, которого у него нет."),
    ("""WITH sheet(receipt, cashier) AS (
  VALUES (71, 'Лена'), (71, 'Лена'), (72, 'Тимур'), (72, 'Инна')
)
SELECT receipt, count(*) AS lines,
       count(DISTINCT cashier) AS people
FROM sheet GROUP BY receipt ORDER BY receipt;""",
     "Договоримся, что у чека один кассир. У чеков 71 и 72 по две строки. У первого один кассир, у второго два. Нарушение выдаёт число разных кассиров. Если после GROUP BY добавить HAVING count(DISTINCT cashier) > 1, останется только чек 72. Блок WITH даёт имя учебным строкам на время запроса. Вставь пример целиком в psql."),
    [
    ("Какой факт зафиксирован в строке","В пункте проката выдали два велосипеда по одному договору. Сколько строк ты ожидаешь увидеть? В списке договоров одну, а в ведомости выданных велосипедов две. Сначала выясни, что регистрирует сотрудник. В нашей ведомости rental означает номер выдачи, client — номер клиента, bike — номер рамы. У одной выдачи ровно один клиент и несколько возможных позиций. Одна рама со временем может попасть в разные выдачи."),
    ("От рассказа к модели", "На концептуальном уровне называем объекты и отношения. Клиент оформляет выдачу, выдача включает велосипеды. На логическом выбираем, как различать объекты, и вводим позиции выдачи. На физическом записываем решение на SQL, выбираем типы, ограничения и индексы. Если сразу начать с CREATE TABLE, легко закрепить в коде неверное понимание договора."),
    ("Что значит стрелка","Правило «у чека один кассир» можно записать как receipt → cashier. Если две строки совпали слева, они обязаны совпасть и справа. Это функциональная зависимость. В прокате договоримся, что номер рамы однозначно задаёт её текущую модель. Тогда bike → model. Обратная стрелка потребовала бы, чтобы в прокате не было даже двух велосипедов одной модели. Такого правила у нас нет."),
    ("Что доказывает контрпример","В выгрузке напротив одной рамы встретились разные названия. Это опровергает согласованность выгрузки с правилом. Выбрать правильное название по этим двум строкам нельзя. Возможно, сотрудник опечатался или номера действуют только внутри филиала. Прежде чем исправлять данные, проверь источник. И наоборот, даже если сегодня у каждого клиента одна выдача, это не запрещает повторный визит завтра."),
    ("Как проверить результат в PostgreSQL","В терминале набери psql. Сначала посмотри SELECT * FROM intake ORDER BY rental, bike; и найди глазами строки с одинаковыми номерами выдачи. В migration.sql создай представление conflicts. После AS идёт твой запрос. В его результат включи только требуемый идентификатор. Агрегат можно использовать в HAVING, даже если в SELECT его нет. Представление сохраняет запрос и покажет новые противоречия при изменении источника. Проверка повторяет работу на двух наборах и откатывает изменения.")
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
for slug,title,key,value,name in [
    ("owner","Два клиента в одном договоре","rental","client","номера клиентов"),
    ("frame","Две модели одной рамы","bike","model","модели"),
]:
    query=f"SELECT {key} FROM intake GROUP BY {key} HAVING count(DISTINCT {value}) > 1"
    lab(slug,title,f"Создай представление conflicts({key}). Верни по одной строке для каждого {key}, у которого встречаются разные {name}. Пропусков нет.",
        f"Если у одного {key} три записи с одним {value}, противоречия нет.",
        f"Сгруппируй по {key} и сравни число разных {value} с единицей.",source,extra,
        "CREATE VIEW conflicts AS\n"+query+";", [(f"SELECT {key} FROM conflicts",query)])


lesson(107,"Первая нормальная форма и повторяющиеся группы",
    "Разверни перечень велосипедов в отдельные позиции и сохрани пустые заявки.",
    ("Заказали третий велосипед", "В анкете есть поля bike_1 и bike_2. Появилась семья с тремя детьми. Разработчик предлагает добавить bike_3. Что произойдёт, когда приедет школьный класс?",
     "Заявка 51  ·  велосипеды 8, 3, 5\nЗаявка 52  ·  пока без велосипедов",
     "Число велосипедов относится к конкретной заявке. Для каждой позиции можно добавить строку, оставив структуру таблицы прежней."),
    ("Сколько позиций нужно заявке 52?", "Ни одной", "Одну с вымышленным номером 0", "Сама заявка уже существует, даже если никто ещё не выбрал велосипед."),
    ("""WITH parcels(id, labels) AS (
  VALUES (11, ARRAY['хрупкое','стекло']), (12, ARRAY[]::text[])
)
SELECT p.id, v.label
FROM parcels p CROSS JOIN LATERAL unnest(p.labels) AS v(label)
ORDER BY p.id, v.label;""",
     "У посылки 11 две наклейки, поэтому она даст две строки. Посылка 12 не даст ни одной. unnest превращает элементы массива в строки, а запись v(label) даёт имя таблице результата и её колонке. LATERAL показывает, что справа используется массив именно текущей посылки. Для функции в FROM это слово можно опустить."),
    [
    ("Когда список становится отдельной таблицей","Номер велосипеда нужен кассиру, чтобы отметить возврат конкретной рамы. В тексте «8,3,5» придётся сначала найти границы каждого номера. Поиск по подстроке найдёт и 18. Нельзя и обычным внешним ключом проверить каждый номер внутри такой строки. В первой нормальной форме (1НФ) для каждого атрибута выбирают область допустимых значений, или домен, и в одной строке хранят одно значение этого домена. Для позиции выдачи нам нужен один номер рамы."),
    ("Граница зависит от задачи", "Для печати на конверте адрес может быть одной строкой. Для расчёта доставки по городу понадобится отдельное поле города. PostgreSQL умеет работать с массивами. Сам факт наличия массива ещё не объясняет, удачна ли модель. Здесь у каждого велосипеда собственный номер, состояние и история возвратов, поэтому его участие в заявке имеет самостоятельный смысл."),
    ("Почему пустая заявка всё равно существует","На вопрос «какие есть позиции?» заявка 52 не должна дать ни строки. На вопрос «сколько позиций в каждой заявке?» нужен ответ 52 и 0. Для второго отчёта начни со всех заявок. Можно узнать длину массива через cardinality или сохранить исходную строку при раскрытии списка через LEFT JOIN LATERAL. Что именно посчитать после такого соединения, разберём на посылках."),
    ("Как сохранить порядок и повторы","В прокате одна рама входит в заявку один раз, порядок выбора не важен. У маршрута иначе. Первая и последняя остановки могут совпадать. Их различает порядковый номер. Если источник уже хранит массив, unnest с WITH ORDINALITY добавляет позиции начиная с 1. Если в источнике отдельные столбцы, дай каждому исходному столбцу его номер до удаления пропусков. Иначе третья остановка может случайно стать второй.")
    ],
    ("Почему нельзя просто завести десять полей для велосипедов?", "Появится искусственный предел, а одну и ту же проверку ссылки придётся повторять для каждого поля."),
    ("В выгрузке встречается велосипед 18", "При поиске велосипеда 8 нашлись заявки с номером 18. Откуда ошибка?", "Поиск подстроки не учитывает границы номера. В таблице позиций проверяют равенство одного числового значения."))
source="""CREATE TABLE intake(rental int PRIMARY KEY, bikes int[] NOT NULL);
INSERT INTO intake VALUES
 (51,'{8,3,5}'), (52,'{}'), (53,'{8}');"""
extra="INSERT INTO intake VALUES (54,'{18,7}'),(55,'{}')"
lab("unpack","Список позиций","Создай представление items(rental,bike). Одна строка на элемент массива. Пустая заявка не даёт позиций.",
    "Велосипед 8 принадлежит двум разным заявкам. Сохрани оба вхождения.","Используй unnest с именем столбца bike.",source,extra,
    "CREATE VIEW items AS SELECT rental, unnest(bikes) AS bike FROM intake;",
    [("SELECT rental,bike FROM items","SELECT rental,unnest(bikes) FROM intake")])
lab("empty","Ни одна заявка не исчезла","Создай представление sizes(rental,qty). Покажи число велосипедов во всех заявках, включая пустые.",
    "При LEFT JOIN пустая заявка сохраняется, но значение bike равно NULL. COUNT(*) сосчитает и эту строку.",
    "Посчитай только непустые номера или воспользуйся cardinality(bikes).",source,extra,
    """CREATE VIEW sizes AS
SELECT rental, count(bike) AS qty
FROM intake LEFT JOIN LATERAL unnest(bikes) AS b(bike) ON true
GROUP BY rental;""",[("SELECT rental,qty FROM sizes","SELECT rental,cardinality(bikes) FROM intake")])


lesson(108,"Вторая нормальная форма и составной ключ",
    "Разберись, почему после ремонта один велосипед внезапно получил два названия.",
    ("Одна наклейка, десять исправлений","На раме 8 заменили наклейку с названием модели. Оператор исправил последнюю выдачу. В отчёте появились две разные модели одного велосипеда.",
     "Заявка 51  ·  рама 8  ·  City  ·  120 ₽\nЗаявка 53  ·  рама 8  ·  Urban ·  150 ₽",
     "По условиям проката название в справочнике всегда текущее. Цена, наоборот, согласована для конкретной позиции и может отличаться."),
    ("Сколько раз нужно хранить текущее название рамы 8?", "Один раз", "По разу на каждую выдачу", "У названия и согласованной цены разные причины измениться."),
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
    ("Как доказать, что ключ минимален","Попробуй найти цену по одному номеру заявки 51. Получилось два варианта, 120 и 200. Попробуй по одной раме 8. Снова два варианта, 120 и 150. А для пары (51, 8) остаётся 120. Правило проката запрещает дважды включать одну раму в одну заявку. Поэтому пара (rental, bike) гарантированно определяет строку. Убрать ни одну часть нельзя. Это минимальный набор, или потенциальный ключ."),
    ("Зависимость от части ключа", "Пара (rental, bike) определяет согласованную цену. А текущее имя модели можно узнать уже по bike. Для значения model одного поля из пары достаточно. Это частичная зависимость. Вторая нормальная форма (2НФ) требует 1НФ и полной зависимости каждого неключевого атрибута от каждого потенциального ключа. Здесь неключевой означает, что атрибут не входит ни в один такой ключ."),
    ("Что сломается при исправлении названия","В исходных данных у рамы 8 две выдачи с разными согласованными ценами и одной текущей моделью. Исправив название только в последней строке, мы получим два текущих названия. Это аномалия обновления. Храни модель один раз на раму. Согласованную цену оставь у позиции. Тогда исправление названия потребует одной записи и не затронет стоимость старых выдач."),
    ("Почему новый id не спасает", "Если присвоить каждой позиции отдельный id, правило уникальности (rental, bike) останется. У таблицы появится ещё один потенциальный ключ. При проверке 2НФ нужно рассмотреть оба. Само появление искусственного идентификатора не устраняет повторяющиеся факты."),
    ("Как проверить результат","Объяви ключи и ограничения в CREATE TABLE. Конструкция CREATE TABLE AS SELECT сама их не перенесёт. Затем заполни справочник через INSERT INTO … SELECT, после него перенеси позиции со ссылками на справочник. Восстанови исходные четыре поля через JOIN по bike. Для рамы 8 должны сохраниться оба договора и обе цены. Попробуй мысленно удалить последнюю выдачу одной рамы. Сведения о самой раме должны остаться в справочнике.")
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
lab("frames","Справочник велосипедов","Создай и заполни frames(bike int, model text). Номер рамы — первичный ключ, модель обязательна. Разным рамам разрешена одна модель.",
    "Учитывай и велосипед, который выдавали много раз.","До вставки убери повторы пары.",source,extra,frames,[frame_rows],frame_bad,["INSERT INTO frames VALUES(19,'City')"])
lab("parts","Разделить выдачи и рамы","Создай и заполни frames(bike int PRIMARY KEY, model text NOT NULL) и parts(rental int, bike int, fee int). Ключ позиции — пара rental и bike. Обязательны ссылка на frames и неотрицательная цена. Запрети удаление используемой рамы.",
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
    ("Куда вернуть велосипед?","Пункт 4 переехал на Набережную. В приложении показывают текущий адрес возврата для каждого договора. Один клиент видит новый адрес, второй едет на старое место.",
     "Договор 61  →  пункт 4  →  Набережная\nДоговор 62  →  пункт 4  →  Лесная",
     "Каждый договор уникален. Проблема возникает, потому что адрес зависит от пункта, а его копия лежит в каждом договоре."),
    ("Что меняется при переезде?", "Адрес пункта", "Номер каждого договора", "Адрес возврата можно получить по номеру пункта, уже указанному в договоре."),
    ("""WITH staff(person, office) AS (VALUES (1, 7), (2, 7)),
     offices(office, street) AS (VALUES (7, 'Мира'))
SELECT s.person, o.street
FROM staff s JOIN offices o ON o.office = s.office
ORDER BY s.person;""",
     "Оба сотрудника работают в офисе 7. Поменяй в примере улицу на Лесную и выполни запрос ещё раз. Одно новое значение видно в двух строках. Если бы мы записали улицу в каждой карточке сотрудника, пришлось бы искать все карточки этого офиса."),
    [
    ("Почему одного столбца в ключе мало для 3НФ","Договоры 61 и 62 оформили в пункте 4 на Лесной. В договоре хранится номер пункта, а в отчёте требуется его сегодняшний адрес. Если пункт переедет, обновить нужно и старые договоры в отчёте. Здесь rental — единственный потенциальный ключ. Зависимости от части ключа уже нет. Но номер договора определяет пункт, а пункт определяет адрес. Получилась цепочка rental → hub → address. Так возникает транзитивная зависимость."),
    ("Как проверить третью нормальную форму","Рассмотри зависимость hub → address. Можно ли по номеру пункта однозначно найти весь договор? Нет, в одном пункте оформляют много договоров. Входит ли адрес хотя бы в один потенциальный ключ? Тоже нет. Два отрицательных ответа показывают нарушение третьей нормальной формы (3НФ)."),
    ("Когда правило выполняется","Набор столбцов, однозначно определяющий строку, называется суперключом. У него могут быть лишние поля. В 3НФ для каждой зависимости X → A, где A ещё не входит в X, либо X должен быть суперключом, либо A должно входить хотя бы в один потенциальный ключ. Выдели справочник пунктов. Теперь hub определяет всю строку справочника. Договор хранит только ссылку. Два разных пункта вправе иметь один адрес. Уникальность адреса не следует из условия."),
    ("Что сверить до переезда и после него","До переезда соедини новые таблицы и сравни результат с intake по всем полям. После переезда совпадение адресов с выгрузкой уже означало бы ошибку. Проверь отдельно, что договоры по-прежнему связаны со своими пунктами, а новый адрес виден у всех договоров изменённого пункта и только у них. Сама выгрузка должна остаться прежней."),
    ("Чей адрес мы храним", "Если в договоре нужен адрес на день подписания, он не обязан совпадать с текущим. Переезд не должен переписывать документ. Тогда речь уже о двух разных фактах. Прежде чем убирать повтор, задай вопрос о времени.")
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
lab("hubs","Миграция договоров","Раздели intake на hubs(hub int, address text) и deals(rental int, hub int). Первое поле каждой таблицы — первичный ключ. Второе обязательно. Договор ссылается на существующий пункт. Перенеси все данные. Удалять используемые пункты нельзя.",
    "Пункт с тем же адресом может иметь другой номер.","Сначала добавь уникальные пары hub и address, затем перенеси договоры.",source,extra,split,
    [("SELECT hub,address FROM hubs","SELECT DISTINCT hub,address FROM intake"),("SELECT rental,hub FROM deals","SELECT rental,hub FROM intake")],
    ["INSERT INTO hubs VALUES(4,'Парк')","INSERT INTO hubs VALUES(11,NULL)","INSERT INTO deals VALUES(61,5)","INSERT INTO deals VALUES(77,NULL)","INSERT INTO deals VALUES(77,17)","DELETE FROM hubs WHERE hub=4"],
    ["INSERT INTO hubs VALUES(11,'Парк')","INSERT INTO deals VALUES(77,4)"])
lab("move","Проверить переезд","Снова создай и заполни hubs и deals по тем же правилам. Создай представление returns(rental,address) с текущим адресом каждого договора. Перенеси только пункт 4 на Набережную. Источник intake должен остаться прежним.",
    "Пользователь открывает договор после переезда. JOIN должен получать актуальное значение.","Выполни UPDATE hubs SET address='Набережная' WHERE hub=4.",source,extra,
    split+"""
CREATE VIEW returns AS SELECT rental,address FROM deals JOIN hubs USING(hub);
UPDATE hubs SET address='Набережная' WHERE hub=4;""",
    [("SELECT hub,address FROM hubs","SELECT DISTINCT hub,CASE WHEN hub=4 THEN 'Набережная' ELSE address END FROM intake"),
     ("SELECT rental,hub FROM deals","SELECT rental,hub FROM intake"),
     ("SELECT rental,address FROM returns","SELECT rental,CASE WHEN hub=4 THEN 'Набережная' ELSE address END FROM intake")],
    ["INSERT INTO deals VALUES(75,99)","DELETE FROM hubs WHERE hub=4"])


lesson(110,"Нормальная форма Бойса — Кодда",
    "Разбери случай, когда 3НФ выполнена, но повторяющееся правило всё ещё можно нарушить.",
    ("Один мастер, две специализации","У проката есть мастерская. По правилам этой мастерской каждый мастер выполняет только один вид работ. На один велосипед назначают максимум одного мастера каждого вида.",
     "Рама 8  ·  тормоза  ·  Лев\nРама 3  ·  тормоза  ·  Лев\nРама 8  ·  колёса   ·  Мая",
     "Имя здесь служит краткой подписью уникального кода мастера. Для тормозов может быть несколько разных мастеров."),
    ("Достаточно ли знать мастера, чтобы определить раму?", "Нет", "Да", "Лев работает с рамами 8 и 3. Но вид работ по коду Льва определить можно."),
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
    ("Можно ли узнать всю строку","Мастер работает с разными рамами, но у него одна специализация. Для каждой рамы по конкретному виду работ назначают не более одного мастера. Итак, mechanic → skill и (bike, skill) → mechanic. Если известны рама и мастер, мы тоже восстановим все три поля, потому что мастер определяет специализацию. Получились два минимальных ключа. Это (bike, skill) и (bike, mechanic). Удали любую часть каждой пары и попробуй объяснить, почему оставшегося поля недостаточно."),
    ("Замыкание множества атрибутов", "Запиши известные поля и добавляй к ним правую часть каждой зависимости, левую часть которой уже знаешь. Повторяй, пока добавлять больше нечего. Это замыкание. Если стартовать с mechanic, добавится skill. Поле bike так и не появится. Значит mechanic не является суперключом."),
    ("Где проходит граница", "В зависимости mechanic → skill справа стоит поле из потенциального ключа. Третья нормальная форма допускает этот случай. Нормальная форма Бойса — Кодда (BCNF) строже. У каждой нетривиальной зависимости слева требуется суперключ. Здесь мастер не определяет раму, поэтому условие нарушено."),
    ("Что сохраняет разделение", "Разделим данные на skills(mechanic, skill) и jobs(bike, mechanic). Общий столбец mechanic определяет целиком строку skills. Поэтому при обратном соединении корректных исходных данных лишние комбинации не появятся. Это декомпозиция без потерь."),
    ("Какое правило потерялось при разделении","Пусть на раме 8 за тормоза отвечает L. Второй мастер N тоже работает с тормозами. Назначение (8, N) допустимо в jobs, хотя в исходной модели оно нарушает правило. В первом задании нужно восстановить корректные строки. Во втором ошибки уже есть в intake. Ищи разные имена мастеров внутри одной пары «рама, работа». Две одинаковые записи одного мастера сами по себе не доказывают конфликт. Аудит найдёт нарушения, но не остановит одновременные записи. Возможность восстановить строки и возможность проверить каждое правило в одной таблице — разные свойства.")
    ],
    ("Зачем рассматривать 3НФ, когда есть более строгая BCNF?", "Иногда важно сохранить возможность проверять исходные зависимости в отдельных таблицах. Отсутствие потерь при JOIN и сохранение зависимостей — разные свойства."),
    ("Мастер прошёл обучение", "Теперь Лев может чинить и тормоза, и колёса. Осталась ли верна старая модель?", "Зависимость mechanic → skill исчезла. Придётся отдельно хранить квалификации и указывать конкретный вид работы в назначении."))
source="""CREATE TABLE intake(bike int, skill text, mechanic text);
INSERT INTO intake VALUES
 (8,'brake','L'),(3,'brake','L'),(8,'wheel','M');"""
extra="INSERT INTO intake VALUES(9,'brake','N'),(9,'wheel','M')"
lab("split","Собрать назначения обратно","Создай и заполни skills(mechanic text PRIMARY KEY, skill text NOT NULL) и jobs(bike int, mechanic text). Ключ jobs — пара полей, мастер обязан быть в skills. Удалять занятого мастера нельзя. Создай представление roster(bike,skill,mechanic) через JOIN.",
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
lab("conflict","Поймать второе назначение","В выгрузке уже есть ошибки. Создай представление collisions(bike,skill), где каждой паре назначено больше одного разного мастера. Каждую проблемную пару выведи один раз.",
    "Две одинаковые записи одного мастера не означают, что пришёл второй.","Сравни число разных mechanic в группе по двум полям.",
    source+"\nINSERT INTO intake VALUES (8,'brake','N'),(3,'brake','L');",
    extra+"; INSERT INTO intake VALUES(9,'wheel','T')",
    """CREATE VIEW collisions AS SELECT bike,skill FROM intake
GROUP BY bike,skill HAVING count(DISTINCT mechanic)>1;""",
    [("SELECT bike,skill FROM collisions","SELECT DISTINCT a.bike,a.skill FROM intake a JOIN intake b USING(bike,skill) WHERE a.mechanic<>b.mechanic")])


lesson(111,"История цен и проверка миграции",
    "Перенеси старые чеки, измени тариф и докажи, что прежние суммы сохранились.",
    ("Почему вчерашний чек стал дороже?","Клиент заплатил 240 рублей за два часа. Ночью стоимость часа подняли до 150 рублей. Утром он скачал чек на 300.",
     "Вчера  ·  2 × 120 ₽ = 240 ₽\nСегодня ·  2 × 150 ₽ = 300 ₽",
     "Программа заново посчитала старую покупку по сегодняшнему тарифу. Ошибка в выборе исходных данных, хотя само умножение верно."),
    ("Какой тариф нужен для повторной печати?", "Согласованный при выдаче", "Текущий", "Цена в договоре остаётся частью истории покупки."),
    ("""WITH sales(receipt, hours, agreed, current_rate) AS (
  VALUES (31, 2, 90, 110), (32, 1, 110, 110)
)
SELECT receipt, hours * agreed AS billed,
       hours * current_rate AS today
FROM sales ORDER BY receipt;""",
     "В первом чеке должны остаться 180 рублей, хотя сегодня те же два часа стоят 220. Второй чек даёт 110 в обоих столбцах. Если проверять только его, ошибку выбора цены не заметить. При переносе сверь хотя бы один чек, у которого ставка успела измениться."),
    [
    ("Какой вопрос задаёт пользователь", "В каталоге он спрашивает, сколько будет стоить час завтра. В истории он спрашивает, сколько заплатил тогда. В первом случае нужна действующая ставка, во втором — значение, согласованное в момент сделки. Даже если сейчас суммы равны, причины их изменения разные."),
    ("Зачем нужен снимок", "Снимок — сохранённое значение на конкретный момент. В нашей задаче одна выдача относится к одной раме. В чеке фиксируем ставку и число часов. Отдельно хранить произведение не обязательно. Условия примера исключают скидки и дробные часы. В реальной системе заранее уточни правила округления и валюту."),
    ("Когда повторение намеренно", "Если отчёт каждый раз суммирует миллионы строк, команда может сохранить и итог за день. Это денормализация — осознанное хранение производного значения. В отличие от договорной цены такой итог можно восстановить по исходным фактам. Прежде чем вводить его, реши, кто пересчитает итог после возврата и какую задержку отчёта можно допустить."),
    ("Как спланировать перенос","Сначала выпиши, что означает одна строка в каждой новой таблице. Создай структуру рядом с исходной и перенеси данные. Сравни каждую строку по номеру, ставке и длительности. Измени текущий тариф и повтори сверку. Для выдачи важна ставка на момент соглашения. В итоговом проекте типографии ту же роль играет цена конкретной позиции счёта. В работающем сервисе отдельно реши, куда попадут покупки, появившиеся во время копирования."),
    ("Как найти пропавшие и лишние чеки","Начни сверку с обеих сторон. Номер есть только в источнике — чек пропущен. Номер есть только в результате — добавлен лишний чек. При совпавшем номере сравни суммы. FULL JOIN сохраняет строки без пары с обеих сторон. Для различий с NULL используй IS DISTINCT FROM. Обычная проверка через <> вернула бы неизвестное значение и WHERE пропустил бы ошибку.")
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
lab("history","Повысить тариф и сохранить чеки","Создай rates(bike int PRIMARY KEY, price int) и receipts(id int PRIMARY KEY, bike int, hours int, sold int). Все поля обязательны, цены неотрицательны, часы положительны. Ссылка на rates обязательна. Перенеси данные. Повысь текущую цену рамы 8 на 10 рублей. Создай представление totals(id,amount) с суммой каждого чека.",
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
    ["INSERT INTO rates VALUES(99,-1)","INSERT INTO rates VALUES(99,NULL)","INSERT INTO receipts VALUES(9,8,0,1)","INSERT INTO receipts VALUES(9,8,1,-1)","INSERT INTO receipts VALUES(9,88,1,1)","INSERT INTO receipts VALUES(9,NULL,1,1)","INSERT INTO receipts VALUES(9,8,NULL,1)","INSERT INTO receipts VALUES(9,8,1,NULL)"],
    ["INSERT INTO receipts VALUES(9,8,1,0)"])
lab("audit","Найти потери при переносе","Есть исходные выдачи и таблица exported с итогами миграции. Создай представление errors(id). Верни номера отсутствующих, лишних и неверно посчитанных чеков. Пустая сумма тоже ошибка.",
    "Общая сумма может совпадать, даже если перепутаны суммы двух клиентов.","После FULL JOIN USING(id) общий id доступен для обеих сторон. Проверь отсутствие каждой стороны и различие сумм.",
    source+"""
CREATE TABLE exported(id int PRIMARY KEY, amount int);
INSERT INTO exported VALUES(1,240),(2,180),(8,150);""",
    extra+"; INSERT INTO exported VALUES(4,NULL),(5,0)",
    """CREATE VIEW errors AS
SELECT id FROM intake i FULL JOIN exported e USING(id)
WHERE i.id IS NULL OR e.id IS NULL
   OR e.amount IS DISTINCT FROM i.hours*i.agreed;""",
    [("SELECT id FROM errors","SELECT id FROM ((SELECT id,hours*agreed FROM intake EXCEPT SELECT id,amount FROM exported) UNION ALL (SELECT id,amount FROM exported EXCEPT SELECT id,hours*agreed FROM intake)) x GROUP BY id")])
