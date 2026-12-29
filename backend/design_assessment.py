"""Fresh PostgreSQL datasets for each entry/exit check in the design block."""
from .rental import lab
from .spec import modules

lessons = {int(m["id"]): m for m in modules}


def case(number, phase, title, rule, fields, rows, extra, answer, outputs, *,
         reject=(), allow=(), view=None, change=None):
    source = f"CREATE TABLE intake({fields});\nINSERT INTO intake VALUES {rows};"
    lab(phase, title, rule + " В migration.sql напиши SQL для переноса всех строк из intake. Исходную таблицу сохрани.",
        "Проверка повторяется с дополнительными строками.", "Проверь, что отличает одну строку от другой.",
        source, "INSERT INTO intake VALUES "+extra, answer,
        [("SELECT "+cols+" FROM "+table, "SELECT "+expected+" FROM intake")
         for table,cols,expected in outputs],
        reject, allow, lesson=lessons[number], view_name=view, change_check=change)


def report(number, phase, title, rule, fields, rows, extra, view, cols, query, change):
    # Compare both initial contents and the response to a change in the source.
    source = f"CREATE TABLE intake({fields});\nINSERT INTO intake VALUES {rows};"
    lab(phase, title, f"Создай представление {view}({cols}). "+rule+" Исходные данные не изменяй.",
        "Учитывай новые строки.", "Сверь число строк результата с условием.",
        source, "INSERT INTO intake VALUES "+extra, f"CREATE VIEW {view} AS "+query+";",
        [("SELECT "+cols+" FROM "+view,query)], lesson=lessons[number],
        view_name=view, refresh="INSERT INTO intake VALUES "+change)


report(106,"entry","Две фамилии в одной карте",
    "Покажи по одному разу номера карт, у которых встречаются разные фамилии. Повтор одной фамилии допустим.",
    "card int, surname text","(1,'Ли'),(1,'Ли'),(2,'Ли'),(2,'Ким')","(3,'Ким'),(3,'Ли')",
    "disputed","card","SELECT card FROM intake GROUP BY card HAVING count(DISTINCT surname)>1","(1,'Лин')")
report(106,"exam","Договоры филиалов",
    "Номер договора уникален только внутри филиала. Верни пары филиал и номер, для которых записано несколько разных клиентов. Повтор одного клиента ошибкой не считается.",
    "branch int, doc int, customer int","(1,8,2),(2,8,3),(1,9,4),(1,9,5)","(1,8,2),(2,9,5)",
    "conflicts","branch,doc","SELECT branch,doc FROM intake GROUP BY branch,doc HAVING count(DISTINCT customer)>1","(2,8,6)")

case(89,"entry","Ячейки выдачи",
    "Создай таблицу lockers(site,slot). Номер ячейки положительный и уникален внутри пункта выдачи. Оба номера обязательны.",
    "site int, slot int","(1,1),(2,1)","(1,2)",
    "CREATE TABLE lockers(site int,slot int CHECK(slot>0),PRIMARY KEY(site,slot)); INSERT INTO lockers SELECT * FROM intake;",
    [("lockers","site,slot","site,slot")],
    reject=["INSERT INTO lockers(site,slot) VALUES "+x for x in ["(1,1)","(3,0)","(3,-1)","(NULL,2)","(2,NULL)"]],
    allow=["INSERT INTO lockers(site,slot) VALUES (1,3),(3,3)"])
case(89,"exam","Номера отправлений",
    "Создай таблицу parcels(id,carrier,code). id уникален во всей системе. Текстовый код уникален в пределах перевозчика. Все поля обязательны.",
    "id int,carrier int,code text","(1,7,'X'),(2,8,'X')","(3,7,'Y')",
    """CREATE TABLE parcels(id int PRIMARY KEY,carrier int NOT NULL,code text NOT NULL,UNIQUE(carrier,code));
INSERT INTO parcels SELECT * FROM intake;""",
    [("parcels","id,carrier,code","id,carrier,code")],
    reject=["INSERT INTO parcels(id,carrier,code) VALUES "+x for x in ["(1,9,'Z')","(4,7,'X')","(4,NULL,'Z')","(4,9,NULL)","(NULL,9,'Z')"]],
    allow=["INSERT INTO parcels(id,carrier,code) VALUES (5,9,'X'),(6,7,'Z')"])


def links(phase,title,rule,tables,columns,rows,extra):
    left,right,edge=tables
    x,y=columns
    put=f"INSERT INTO {edge}({x},{y}) VALUES "
    case(105,phase,title,rule+f" Создай таблицы {left}({x}), {right}({y}) и {edge}({x},{y}). Каждый объект хранится один раз. Обе ссылки обязательны. Запрети повторы пар и удаление связанных объектов.",
        f"{x} int,{y} int",rows,extra,
        f"""CREATE TABLE {left}({x} int PRIMARY KEY);
CREATE TABLE {right}({y} int PRIMARY KEY);
CREATE TABLE {edge}({x} int REFERENCES {left},{y} int REFERENCES {right},PRIMARY KEY({x},{y}));
INSERT INTO {left} SELECT DISTINCT {x} FROM intake;
INSERT INTO {right} SELECT DISTINCT {y} FROM intake;
INSERT INTO {edge} SELECT DISTINCT {x},{y} FROM intake;""",
        [(left,x,"DISTINCT "+x),(right,y,"DISTINCT "+y),(edge,x+","+y,"DISTINCT "+x+","+y)],
        reject=[put+v for v in ("(1,1)","(99,1)","(1,99)","(NULL,1)","(1,NULL)")]+[
            f"DELETE FROM {left} WHERE {x}=1",f"DELETE FROM {right} WHERE {y}=1",
            f"INSERT INTO {left}({x}) VALUES (1)",f"INSERT INTO {right}({y}) VALUES (1)"],
        allow=[put+"(2,2)"])

links("entry","Авторы статей","Статью пишут несколько авторов. Автор может написать несколько статей.",
      ("authors","articles","credits"),("author","article"),"(1,1),(1,2),(2,1)","(1,1),(3,2)")

case(105,"exam","Место на рейсе",
    "Создай таблицы seats(flight,seat) и tickets(ticket,flight,seat). Место определяется парой рейс и номер места. Номер билета уникален. На одно существующее место продаётся максимум один билет. Все поля обязательны. Проданное место нельзя удалить.",
    "ticket int,flight int,seat int","(1,10,1),(2,20,2)","(3,10,2)",
    """CREATE TABLE seats(flight int,seat int,PRIMARY KEY(flight,seat));
CREATE TABLE tickets(ticket int PRIMARY KEY, flight int NOT NULL, seat int NOT NULL,
 UNIQUE(flight,seat), FOREIGN KEY(flight,seat) REFERENCES seats);
INSERT INTO seats SELECT flight,seat FROM intake;
INSERT INTO tickets SELECT * FROM intake;""",
    [("seats","flight,seat","flight,seat"),("tickets","ticket,flight,seat","ticket,flight,seat")],
    reject=["INSERT INTO tickets(ticket,flight,seat) VALUES "+x for x in ["(4,20,1)","(4,10,1)","(4,NULL,1)","(4,10,NULL)"]]+[
        "DELETE FROM seats WHERE flight=10 AND seat=1",
        "INSERT INTO seats(flight,seat) VALUES (10,9); INSERT INTO tickets(ticket,flight,seat) VALUES (1,10,9)"],
    allow=["INSERT INTO seats(flight,seat) VALUES (20,1); INSERT INTO tickets(ticket,flight,seat) VALUES (4,20,1)"])

report(107,"entry","Контакты получателя",
    "Для каждого указанного номера телефона выведи номер получателя и телефон. Пропускай NULL, одинаковый телефон одного человека выведи один раз.",
    "person int,home text,work text","(1,'01','02'),(2,'01',NULL)","(3,NULL,NULL),(4,'03','03')",
    "phones","person,phone","SELECT person,home AS phone FROM intake WHERE home IS NOT NULL UNION SELECT person,work FROM intake WHERE work IS NOT NULL","(5,NULL,'04')")
report(107,"exam","Остановки маршрута",
    "Перенеси каждую остановку в отдельную строку с исходным номером позиции 1, 2 или 3. Пропусти NULL. Сохрани возврат на ту же остановку и исходные номера даже при пропуске.",
    "route int,a text,b text,c text","(1,'A','B','A'),(2,'A',NULL,'C')","(3,NULL,NULL,NULL),(4,'X','X',NULL)",
    "stops","route,pos,station",
    "SELECT route,1 AS pos,a AS station FROM intake WHERE a IS NOT NULL UNION ALL SELECT route,2,b FROM intake WHERE b IS NOT NULL UNION ALL SELECT route,3,c FROM intake WHERE c IS NOT NULL","(5,NULL,'K',NULL)")

case(108,"entry","Гости фестиваля",
    "Раздели данные на guests(guest,nickname) и visits(guest,day_no). Псевдонимы могут совпадать. У гостя один псевдоним и максимум одно посещение за день. Каждое посещение требует существующего гостя. NULL запрещён.",
    "guest int,nickname text,day_no int","(1,'fox',1),(1,'fox',2),(2,'fox',1)","(3,'owl',1)",
    """CREATE TABLE guests(guest int PRIMARY KEY,nickname text NOT NULL);
CREATE TABLE visits(guest int REFERENCES guests,day_no int,PRIMARY KEY(guest,day_no));
INSERT INTO guests SELECT DISTINCT guest,nickname FROM intake;
INSERT INTO visits SELECT guest,day_no FROM intake;""",
    [("guests","guest,nickname","DISTINCT guest,nickname"),("visits","guest,day_no","guest,day_no")],
    reject=["INSERT INTO guests(guest,nickname) VALUES (1,'cat')","INSERT INTO guests(guest,nickname) VALUES (4,NULL)",
            "INSERT INTO visits(guest,day_no) VALUES (99,1)","INSERT INTO visits(guest,day_no) VALUES (1,1)","INSERT INTO visits(guest,day_no) VALUES (NULL,4)"],
    allow=["INSERT INTO visits(guest,day_no) VALUES (2,2)"])

case(108,"exam","Комплект для сборки",
    "У детали одно название. Количество детали зависит от комплекта и всегда положительно. Создай parts(part,label) и needs(kit,part,qty). Деталь встречается в комплекте один раз и должна существовать. Все поля обязательны.",
    "kit int,part int,label text,qty int","(1,1,'гайка',3),(2,1,'гайка',2),(2,2,'винт',1)","(3,3,'винт',8)",
    """CREATE TABLE parts(part int PRIMARY KEY,label text NOT NULL);
CREATE TABLE needs(kit int,part int REFERENCES parts,qty int NOT NULL CHECK(qty>0),PRIMARY KEY(kit,part));
INSERT INTO parts SELECT DISTINCT part,label FROM intake;
INSERT INTO needs SELECT kit,part,qty FROM intake;""",
    [("parts","part,label","DISTINCT part,label"),("needs","kit,part,qty","kit,part,qty")],
    reject=["INSERT INTO needs(kit,part,qty) VALUES "+x for x in ["(1,1,7)","(1,99,2)","(1,2,0)","(1,2,-1)","(1,2,NULL)"]]+["INSERT INTO parts(part,label) VALUES (1,'болт')"],
    allow=["INSERT INTO needs(kit,part,qty) VALUES (1,2,1)"])

case(109,"entry","Отдел сотрудника",
    "У сотрудника один отдел. Название принадлежит отделу, названия разных отделов могут совпасть. Создай departments(dept,title) и staff(person,dept). Номера сотрудников и отделов уникальны в своих таблицах, поля обязательны. Запрети ссылки на неизвестный отдел.",
    "person int,dept int,title text","(1,3,'Офис'),(2,3,'Офис')","(3,5,'Офис')",
    """CREATE TABLE departments(dept int PRIMARY KEY,title text NOT NULL);
CREATE TABLE staff(person int PRIMARY KEY,dept int NOT NULL REFERENCES departments);
INSERT INTO departments SELECT DISTINCT dept,title FROM intake;
INSERT INTO staff SELECT person,dept FROM intake;""",
    [("departments","dept,title","DISTINCT dept,title"),("staff","person,dept","person,dept")],
    reject=["INSERT INTO departments(dept,title) VALUES (3,'Бар')","INSERT INTO staff(person,dept) VALUES (1,3)","UPDATE staff SET dept=99 WHERE person=1","UPDATE staff SET dept=NULL WHERE person=1"],
    allow=["INSERT INTO staff(person,dept) VALUES (8,3)"])

case(109,"exam","Переезд пункта выдачи",
    "Посылка направлена в один существующий пункт. Текущий адрес определяется пунктом. Создай hubs(hub,address), parcels(parcel,hub) и представление destinations(parcel,address). Номера посылок и пунктов уникальны в своих таблицах. NULL запрещён. После смены адреса представление должно показывать новый адрес.",
    "parcel int,hub int,address text","(1,7,'Луг'),(2,7,'Луг')","(3,9,'Луг')",
    """CREATE TABLE hubs(hub int PRIMARY KEY,address text NOT NULL);
CREATE TABLE parcels(parcel int PRIMARY KEY,hub int NOT NULL REFERENCES hubs);
INSERT INTO hubs SELECT DISTINCT hub,address FROM intake;
INSERT INTO parcels SELECT parcel,hub FROM intake;
CREATE VIEW destinations AS SELECT parcel,address FROM parcels JOIN hubs USING(hub);""",
    [("hubs","hub,address","DISTINCT hub,address"),("parcels","parcel,hub","parcel,hub"),("destinations","parcel,address","parcel,address")],
    view="destinations",
    reject=["UPDATE parcels SET hub=99 WHERE parcel=1","INSERT INTO hubs(hub,address) VALUES (7,'Бор')","INSERT INTO parcels(parcel,hub) VALUES (1,7)","UPDATE hubs SET address=NULL WHERE hub=7"],
    allow=["INSERT INTO parcels(parcel,hub) VALUES (5,7)"],
    change=("UPDATE hubs SET address='Бор' WHERE hub=7","SELECT parcel,address FROM destinations","SELECT parcel,CASE WHEN hub=7 THEN 'Бор' ELSE address END FROM intake"))

report(110,"entry","Нарушенное правило школы",
    "Каждый преподаватель ведёт один предмет. Укажи однократно каждого преподавателя, для которого выгрузка нарушает это правило. Количество учеников не ограничено.",
    "student int,tutor int,subject text","(1,2,'A'),(2,2,'A'),(3,4,'B'),(4,4,'C')","(5,6,'C'),(5,6,'D')",
    "issues","tutor","SELECT tutor FROM intake GROUP BY tutor HAVING count(DISTINCT subject)>1","(9,2,'B')")
report(110,"exam","Два наставника по одному предмету",
    "Один наставник ведёт один предмет. По каждому предмету у команды должен быть только один наставник. Выведи нарушающие второе правило пары команда и предмет, без дублей. Повтор одного назначения допустим.",
    "team int,mentor int,topic text","(1,2,'A'),(1,3,'A'),(1,4,'B'),(2,2,'A')","(2,2,'A'),(2,4,'B')",
    "overlaps_found","team,topic","SELECT team,topic FROM intake GROUP BY team,topic HAVING count(DISTINCT mentor)>1","(2,3,'A')")

case(90,"entry","Тариф поездки",
    "Создай rides(trip,rate,charged). Номер поездки уникален, тариф может повторяться, историческая стоимость charged неотрицательна и может отличаться для одного тарифа. Все поля обязательны.",
    "trip int,rate int,charged int","(1,3,200),(2,3,240)","(3,3,0)",
    """CREATE TABLE rides(trip int PRIMARY KEY,rate int NOT NULL,charged int NOT NULL CHECK(charged>=0));
INSERT INTO rides SELECT * FROM intake;""",
    [("rides","trip,rate,charged","trip,rate,charged")],
    reject=["INSERT INTO rides(trip,rate,charged) VALUES "+x for x in ["(1,4,50)","(4,3,-1)","(4,3,NULL)","(4,NULL,1)","(NULL,3,0)"]],
    allow=["INSERT INTO rides(trip,rate,charged) VALUES (9,3,0)"])
case(90,"exam","Абонементы до повышения цен",
    "Создай plans(plan_id,price) для текущего прайса и sales(receipt,plan_id,paid) для продаж. price и paid неотрицательны. Номер плана и номер чека уникальны в своих таблицах, все поля обязательны. Продажа ссылается на существующий план. Изменение прайса не меняет оплаченные суммы.",
    "receipt int,plan_id int,price int,paid int","(1,7,500,350),(2,7,500,500)","(3,8,500,0)",
    """CREATE TABLE plans(plan_id int PRIMARY KEY,price int NOT NULL CHECK(price>=0));
CREATE TABLE sales(receipt int PRIMARY KEY,plan_id int NOT NULL REFERENCES plans,paid int NOT NULL CHECK(paid>=0));
INSERT INTO plans SELECT DISTINCT plan_id,price FROM intake;
INSERT INTO sales SELECT receipt,plan_id,paid FROM intake;""",
    [("plans","plan_id,price","DISTINCT plan_id,price"),("sales","receipt,plan_id,paid","receipt,plan_id,paid")],
    reject=["UPDATE plans SET price=-1","UPDATE sales SET paid=-1","UPDATE sales SET plan_id=99","UPDATE sales SET paid=NULL","INSERT INTO sales(receipt,plan_id,paid) VALUES (1,7,1)","INSERT INTO plans(plan_id,price) VALUES (7,10)"],
    allow=["INSERT INTO sales(receipt,plan_id,paid) VALUES (8,7,0)"],
    change=("UPDATE plans SET price=900 WHERE plan_id=7","SELECT receipt,paid FROM sales","SELECT receipt,paid FROM intake"))

report(111,"entry","Стоимость тиража",
    "Каждая строка задаёт позицию заказа. Верни номер заказа и итог по всем позициям. Умножай количество на цену печати в момент заказа, текущая цена справочная.",
    "job int,qty int,at_sale int,today int","(1,2,40,50),(1,3,10,10),(2,1,0,50)","(3,4,10,11)",
    "bills","job,total","SELECT job,sum(qty*at_sale) AS total FROM intake GROUP BY job","(2,2,50,60)")
report(111,"exam","Аудит после переноса",
    "В каждой строке есть исходные количество и цена, а также сумма после переноса. Покажи по каждому документу с ошибками номер и число ошибочных строк. Ошибка — новая сумма отсутствует либо отличается от произведения количества на цену. Взаимная компенсация ошибок не исправляет строки.",
    "doc int,qty int,price int,migrated int","(1,2,5,9),(1,2,5,11),(2,3,4,12)","(3,1,0,NULL),(4,1,0,0)",
    "bad_docs","doc,errors","SELECT doc,count(*) AS errors FROM intake WHERE migrated IS NULL OR migrated<>qty*price GROUP BY doc","(2,1,1,NULL)")
