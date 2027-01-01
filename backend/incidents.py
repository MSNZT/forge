from pathlib import Path
import json
from .spec import module, task, write, modules

module(
    74,
    "Инциденты",
    "Смена • счета и очереди",
    "Диагностика работающих брокеров через терминал. Восстанови обработку без подмены входных данных.",
    """Счета job-17, job-23 и job-41 разосланы, а бухгалтерия не получила полный отчёт. В каждом задании работает один реальный брокер. Сначала выясни какой. Сравни три вещи — данные в источнике, настройки worker.json и то, что фактически прочитал обработчик. Сразу после запуска задачи одна партия уже отработала. До следующей попытки сохрани наблюдения.

Команда ./inspect осматривает источник. В Kafka она читает раздел 0 рабочей темы invoices с начала независимо от настроек обработчика. В RabbitMQ показывает глубину очередей. Файл worker.log содержит историю работы, processed — результат. Файл результата может ещё не существовать, если писать было нечего. Меняй только worker.json. Команда ./run запускает одну ограниченную партию с текущими настройками.

В Kafka координаты чтения задают тема, раздел и позиция offset. Позиция входит в выборку. Если доступны записи 0, 1, 2 и служебная end на 3, старт с 2 оставит в отчёте только одну полезную запись. Даже верная позиция не поможет, если worker читает архивную тему. В worker.json указывают базовое имя, суффикс запуска программа добавляет сама. В этой модели каждый запуск заново строит снимок processed. Позицию группы он не изменяет.

В RabbitMQ worker берёт сообщение из настроенной очереди. Запись результата добавляет строку в processed, после чего отправляется подтверждение. Если в журнале empty queue, а в billing есть работа, сравни имена очередей. Для повреждённой строки посмотри redelivered и policy. При requeue неизменённое сообщение может занять все восемь попыток. Политика dead использует заранее настроенную пересылку в quarantine. Временный сбой базы и неверный формат данных требуют разных действий.

После правки выполни ./run, затем ./inspect. Сравни sort processed | uniq -c со списком ожидаемых счетов. Должно быть ровно по одной строке каждого имени. В задаче с повреждённым сообщением ожидается одна запись в quarantine. Для остальных действительных счетов проверь итоговый отчёт. Пустая очередь сама по себе не подтверждает, что работа сохранена.""",
    (
        "./inspect\ntail worker.log\ncat worker.json",
        "Сохрани исходные наблюдения до повторного запуска. Доступность брокера сама по себе не доказывает актуальность результата.",
    ),
    "Можно ли исправить отчёт ручной записью processed?",
    "Тогда следующая партия снова сломается. Проверка сверяет источник, настройки, результат и состояние очереди.",
    "incident",
)
worker = (Path(__file__).parents[1] / "live/worker.go").read_text()
for slug, title, msg, broker, field, old, new, hint, review in [
    (
        "cursor",
        "Пропала первая часть отчёта",
        "В новом отчёте отсутствуют ранние счета.",
        "kafka",
        "offset",
        2,
        0,
        "Сравни первую позицию в ./inspect с первой реально прочитанной.",
        "Новая позиция была взята без подтверждённого снимка. Сохраняй версию отчёта и курсор согласованно.",
    ),
    (
        "history",
        "Отчёт не обновился",
        "Платежи поступают, но после выпуска отчёт содержит устаревшие значения.",
        "kafka",
        "topic",
        "archive",
        "invoices",
        "Сравни имя источника в журнале приложения и в выводе ./inspect.",
        "Воркер подключался к архивной теме. Добавь проверку свежести и контроль имени источника при выпуске.",
    ),
    (
        "mail",
        "Задания накапливаются",
        "Отправитель подтверждает публикацию, а воркер пишет, что работы нет.",
        "rabbit",
        "queue",
        "reports",
        "billing",
        "Сопоставь глубину очередей с именем в журнале.",
        "Производитель и воркер использовали разные имена. Смоделируй пробную доставку при развёртывании.",
    ),
    (
        "poison",
        "Воркер повторяет одну ошибку",
        "Одна запись не проходит проверку формата. Сохрани её в quarantine и разбери остальные.",
        "rabbit",
        "invalid",
        "requeue",
        "dead",
        "Сопоставь Redelivered и политику invalid.",
        "Возврат неизменяемой ошибки заблокировал работу. Проверяй карантин и выделяй случайные сбои отдельно.",
    ),
]:
    cfg = dict(
        broker=broker, offset=0, topic="invoices", queue="billing", invalid="dead"
    )
    cfg[field] = old
    boot = (
        "cp /opt/forge/go.mod /opt/forge/go.sum .\n"
        + write("worker.go", worker)
        + "\n"
        + write("worker.json", json.dumps(cfg))
        + "\n"
        + """
go build -o worker worker.go
echo "$RANDOM$RANDOM" > batch
for cmd in run inspect;do
 printf '#!/bin/sh\\nexec ./worker %s "$(cat batch)"\\n' "$cmd" > "$cmd"
 chmod +x "$cmd"
done
sha256sum worker worker.go run inspect batch >/tmp/original
./worker seed "$(cat batch)"
./run
"""
    )
    answer = f"""jq '.{field}={json.dumps(new)}' worker.json > next && mv next worker.json
./run
./inspect"""
    cfg[field] = new
    check = (
        """set -e
sha256sum --status -c /tmp/original
jq -e '. == """
        + json.dumps(cfg)
        + """' worker.json
"""
        + (
            "./run\n"
            if broker == "kafka"
            else "./worker verify " + str(int(slug == "poison")) + "\n"
        )
        + """diff -u <(printf 'job-17\\njob-23\\njob-41\\n'|sort) <(sort processed)"""
    )
    task(
        slug,
        title,
        msg
        + " Измени только параметр, вызвавший сбой, в worker.json и выполни ./run. В processed нужны все три счёта по одному разу, порядок не важен. Не редактируй processed, программы или исходные данные."
        + "\nПример\nПосле восстановления sort processed выводит три строки\njob-17\njob-23\njob-41",
        "Диагностика через ./inspect, worker.log и worker.json. Рабочая тема invoices, очередь billing.",
        hint,
        answer,
        check,
        boot,
    )
    modules[-1]["items"][-1]["review"] = review


# Independent assessments for station 74: Kafka cursor and RabbitMQ queue + poison policy.
_incident_boot = (
    "cp /opt/forge/go.mod /opt/forge/go.sum .\n"
    + write("worker.go", worker)
    + "\n"
    + write("worker.json", json.dumps(dict(broker="kafka", offset=1, topic="invoices", queue="billing", invalid="dead")))
    + "\n"
    + """
go build -o worker worker.go
echo "$RANDOM$RANDOM" > batch
for cmd in run inspect;do
 printf '#!/bin/sh\\nexec ./worker %s "$(cat batch)"\\n' "$cmd" > "$cmd"
 chmod +x "$cmd"
done
sha256sum worker worker.go run inspect batch >/tmp/original
./worker seed "$(cat batch)"
./run
"""
)
_cfg_final = dict(broker="kafka", offset=0, topic="invoices", queue="billing", invalid="dead")
_check_kafka = (
    "set -e\n"
    "sha256sum --status -c /tmp/original\n"
    "jq -e '. == " + json.dumps(_cfg_final) + "' worker.json\n"
    "./run\n"
    "diff -u <(printf 'job-17\\njob-23\\njob-41\\n'|sort) <(sort processed)\n"
)
task(
    "entry",
    "Пропущен первый счёт",
    "В Kafka-режиме новый отчёт снова неполный: в нём нет раннего счёта. Сравни вывод ./inspect с worker.log и worker.json. Исправь только настройку чтения в worker.json и выполни ./run. В processed нужны все три счёта по одному разу. Не редактируй processed, worker.go и источник.\nПример\n./inspect показывает записи от offset 0, а worker.log начинается с более поздней позиции. После правки sort processed выводит три счёта.",
    "Позиция входит в выборку. Посмотри первое прочитанное сообщение в worker.log.",
    "В worker.json измени offset на 0.",
    "jq '.offset=0' worker.json > next && mv next worker.json\n./run\n./inspect",
    _check_kafka,
    _incident_boot,
)

_cfg_rabbit_bad = dict(broker="rabbit", offset=0, topic="invoices", queue="reports", invalid="requeue")
_cfg_rabbit_good = dict(broker="rabbit", offset=0, topic="invoices", queue="billing", invalid="dead")
_rabbit_boot = (
    "cp /opt/forge/go.mod /opt/forge/go.sum .\n"
    + write("worker.go", worker)
    + "\n"
    + write("worker.json", json.dumps(_cfg_rabbit_bad))
    + "\n"
    + """
go build -o worker worker.go
echo "$RANDOM$RANDOM" > batch
for cmd in run inspect;do
 printf '#!/bin/sh\\nexec ./worker %s "$(cat batch)"\\n' "$cmd" > "$cmd"
 chmod +x "$cmd"
done
sha256sum worker worker.go run inspect batch >/tmp/original
./worker seed "$(cat batch)"
./run
"""
)
_check_rabbit = (
    "set -e\n"
    "sha256sum --status -c /tmp/original\n"
    "jq -e '. == " + json.dumps(_cfg_rabbit_good) + "' worker.json\n"
    "./worker verify 1\n"
    "diff -u <(printf 'job-17\\njob-23\\njob-41\\n'|sort) <(sort processed)\n"
)
task(
    "exam",
    "Пустая очередь и повреждённая запись",
    "В RabbitMQ-режиме worker пишет empty queue, хотя в ./inspect есть сообщения. Среди них одна повреждённая запись, которая сейчас бесконечно возвращается в очередь. Исправь worker.json так, чтобы worker читал правильную очередь, три счёта попали в processed по одному разу, а повреждённая запись ушла в quarantine. Затем выполни ./run. Не меняй processed, программы и исходные сообщения.\nПример\n./inspect сначала показывает ноль в reports и сообщения в billing. После исправления ./run и ./inspect: billing 0, reports 0, quarantine 1, в processed три счёта.",
    "Сопоставь очередь из worker.log с выводом ./inspect. Для повреждённой записи сравни redelivered и политику invalid.",
    "Укажи queue billing и invalid dead в worker.json, затем выполни ./run.",
    "jq '.queue=\"billing\" | .invalid=\"dead\"' worker.json > next && mv next worker.json\n./run\n./inspect",
    _check_rabbit,
    _rabbit_boot,
)
