"use strict";
let session = null;
const panel = $("#hub"),
  modal = $("#map"),
  moduleBy = (id) => state.modules.find((m) => m.id === id),
  byID = (id) => all.find((t) => t.id === id),
  sessionKey = "forge-round-3";
const routes = () => [...new Set(state.modules.map((m) => m.route))];
function storeRound() {
  if (session) roundStore.setItem(sessionKey, JSON.stringify(session));
  else roundStore.removeItem(sessionKey);
}
function restoreSession(current) {
  try {
    let s = JSON.parse(roundStore.getItem(sessionKey));
    if (
      Array.isArray(s?.ids) &&
      s.ids.length &&
      s.ids.every((id) => byID(id)) &&
      Number.isInteger(s.pos) &&
      s.ids[s.pos] &&
      s.passed &&
      Number.isFinite(s.start) &&
      (!current || current === s.ids[s.pos])
    )
      session = s;
  } catch {}
}
function codeKey() {
  return session
    ? "forge-session-" + session.start + "-" + item.id
    : "forge-code-" + item.id;
}
function watch(k = "brackets") {
  const frame = element("iframe", "");
  frame.title = "Интерактивный алгоритм";
  if (window.localAtlas)
    frame.srcdoc = window.localAtlas.replaceAll(
      "location.hash.slice(1)",
      JSON.stringify(k || "brackets"),
    );
  else frame.src = "/static/atlas.html#" + (k || "brackets");
  $("#screen").replaceChildren(frame);
  $("#viewer").showModal();
  routing.panel("atlas-"+(k||"brackets"));
}
$("#viewer").onclose = () => $("#screen").replaceChildren();
$("#back").onclick = () => $("#viewer").close();
$("#atlas").onclick = () => watch(item?.visual);
$("#closeMap").onclick = () => modal.close();
function show(title, description) {
  panel.replaceChildren(
    element("h1", title),
    element("p", description, "intro"),
  );
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function picker(entries) {
  const s = element("select", "");
  for (let [id, name] of entries) s.add(new Option(name, id));
  return s;
}
function box(title, txt) {
  let d = element("section", "", "referenceBlock");
  d.append(element("h3", title), element("pre", txt));
  return d;
}
function markCheck(ok) {
  if (!session) return;
  session.attempts++;
  if (ok) session.passed[item.id] = true;
  if (session.assessment?.exam && session.ids.every(id=>session.passed[id]))
    draftStore.setItem("exam:"+session.assessment.key,"passed");
  storeRound();
}
function clock() {
  let e = $("#clock");
  if (e && session) {
    let s = Math.floor((Date.now() - session.start) / 1000);
    e.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  }
}
setInterval(clock, 1000);
function enrich(r, mode) {
  const m = moduleNow;
  if (session) {
    let bar = element("div", "", "round");
    bar.append(
      element(
        "b",
        session.kind + " · " + (session.pos + 1) + "/" + session.ids.length,
      ),
      Object.assign(element("span", ""), { id: "clock" }),
      button("Итоги", summary),
    );
    r.prepend(bar);
    clock();
  }
  if (mode === "task") {
    let goal = r.querySelector(".goal");
    const schema = item.inputSchema ?? m.schema;
    if (schema) goal.after(box(item.inputSchema ? "Исходные таблицы" : "Схема и данные стенда",schema));
    if (item.visual && (!session?.blind || session.passed[item.id]))
      goal.after(
        button("▷　Посмотреть по шагам", () => watch(item.visual), "demo"),
      );
    if (session?.blind && (session.assessment || !session.passed[item.id])) {
      if ((session.kind === "Дежурство" || session.assessment) && m.id === "61") {
        goal.after(
          element(
            "p",
            "Стартовая информация доступна в api.log и service.py. Штатный запуск через bash start-api. После исправления проверь оба адреса.",
            "filetip",
          ),
        );
      }
    }
    if (item.stack) {
      const support = element("div", "", "labInfo");
      support.append(
        element("b", item.stack),
        element(
          "small",
          m.capstone
            ? "После запуска открой Grafana в панели терминала. Сводка в терминале — ./inspect"
            : item.kind
            ? "Отдельный кластер kind"
            : item.services?.includes("k6")
              ? "k6 и Go API внутри лаборатории"
              : item.services
                ? "Локальный стенд · свои сервисы на задачу"
                : "Внутри контейнера Go",
        ),
      );
      goal.before(support);
    }
    if (m.id === "74")
      goal.after(
        element(
          "p",
          "Начни с ./inspect и cat worker.json. Проверь worker.log. Меняй только worker.json, затем выполни ./run.",
          "filetip",
        ),
      );
    if (item.go || item.id==='142-observe') {
      const signature = item.starter
        .split("\n")
        .filter((line) => line.startsWith("func "))
        .at(-1);
      if(state.reading) goal.after(box("Шаблон solution.go", item.starter));
      if (signature && !item.id.endsWith("-final"))
        goal.after(
          element("pre", signature.replace(/\s*\{$/, ""), "signature"),
        );
    }
    if (item.review && (session ? session.passed[item.id] : done(item)))
      goal.after(
        element(
          "p",
          "Разбор смены. " +
            item.review +
            " В заметках запиши влияние, причину и профилактику.",
          "note",
        ),
      );
  }
  if (mode === "theory") {
    if (m.go && m.id !== "73" && !state.reading) {
      const guide = element("section", "", "referenceBlock");
      const flags = m.env === "race" ? " -race" : "";
      guide.append(
        element("h3", "Как проверить свой код"),
        element("p", "Сохрани solution.go. В терминале отформатируй файл, запусти тесты и проверь код с помощью go vet."),
        element("pre", "$ gofmt -w solution.go\n$ go test" + flags + " -count=1 -v\n$ go vet ./...", "transcript"),
        element("p", "После gofmt загрузи файл обратно в редактор. Свои тесты добавляй в отдельный файл с окончанием _test.go в пакете lab. Кнопка проверки использует только solution.go и восстановленный contract_test.go.")
      );
      r.append(guide);
    }
  }
}
async function transition(t, next) {
  if (busy || !t) return;
  if (run) {
    if (!confirm("Сменить лабораторию и удалить её временные файлы?")) return;
    if (!(await action("stop"))) return;
  }
  if (session && session.start !== next?.start)
    for (let id of session.ids)
      draftStore.removeItem("forge-session-" + session.start + "-" + id);
  session = next;
  storeRound();
  modal.close();
  $("#search").value = "";
  item = null;
  await select(t);
  if (session?.kind === "Дежурство" && !state.reading) await action("start");
}
function openRoundTask(t) {
  if (!session) return;
  const pos = session.ids.indexOf(t.id);
  if (pos < 0 || pos === session.pos) return;
  return transition(t, { ...session, pos });
}
function choose(t) {
  if (session) {
    if (
      confirm(
        "Завершить текущую серию и открыть обычное задание? Черновики серии будут удалены.",
      )
    )
      return transition(t, null);
  } else {
    modal.close();
    select(t);
  }
}
function move(delta) {
  if (!session) return courseMove(delta);
  let pos = session.pos + delta;
  if (pos >= session.ids.length) return summary();
  if (pos >= 0) transition(byID(session.ids[pos]), { ...session, pos });
}
function summary() {
  if (!session || busy) return;
  show(
    session.kind + " · итоги",
    Object.keys(session.passed).length +
      " из " +
      session.ids.length +
      " решено в этой серии. Проверок — " +
      session.attempts +
      ". Время — " +
      Math.floor((Date.now() - session.start) / 1000) +
      " с. Выбери задачу, чтобы вернуться к ней.",
  );
  if(session.assessment) blockReport();
  for (let [pos, id] of session.ids.entries())
    panel.append(
      button(
        (session.passed[id] ? "✓  " : "○  ") + byID(id).title,
        () =>
          pos === session.pos
            ? modal.close()
            : transition(byID(id), { ...session, pos }),
        "line",
      ),
    );
  if (session.assessment) return;
  panel.append(
    button(
      "Завершить и удалить черновики серии",
      () => transition(item, null),
      "primary",
    ),
  );
}
function roadmap() {
  if (!state || busy) return;
  show(
    "Карта обучения",
    "Выбери урок, чтобы открыть его. Связи подсказывают, какие темы пригодятся.",
  );
  let filters = element("div", "", "chips"),
    grid = element("div", "", "roads");
  panel.append(filters, grid);
  function render(filter) {
    grid.replaceChildren();
    for (const b of filters.children)
      b.classList.toggle("picked", b.textContent === filter);
    for (let route of routes()) {
      let list = state.modules.filter(
        (m) =>
          m.route === route &&
          (filter === "Все ветки" ||
            route === filter ||
            (filter === "С нуля" && !m.requires.length) ||
            (filter === "База пройдена" &&
              m.requires.every((id) => moduleBy(id).items.every(done)) &&
              !m.items.every(done))),
      );
      if (!list.length) continue;
      let col = element("div", "", "road"),
        a = list.flatMap((m) => m.items);
      col.append(
        element("small", a.filter(done).length + " / " + a.length + " задач"),
        element("h2", route),
        element("p", list[0].routeGoal),
      );
      for (let m of list) {
        let entry = element("div", "", "node");
        entry.id = "node" + m.id;
        entry.append(
          button(
            m.id + "　" + m.title,
            () => {
              modal.close();
              scope = trackFor(m).key;
              learn(m, 0);
            },
            "nodeTitle",
          ),
          element(
            "small",
            m.items.filter(done).length +
              "/" +
              m.items.length +
              (m.engine ? " · вложенный Docker" : m.kind ? " · kind" : ""),
          ),
        );
        let deps = element("div", "", "deps");
        deps.append(
          element("span", m.requires.length ? "После" : "Можно отдельно"),
        );
        for (let id of m.requires)
          deps.append(
            button(
              id + " " + moduleBy(id).title,
              () => {
                render("Все ветки");
                let n = $("#node" + id);
                n.scrollIntoView({ block: "center" });
                n.classList.add("flash");
              },
              moduleBy(id).items.every(done) ? "ready" : "",
            ),
          );
        entry.append(deps);
        col.append(entry);
      }
      grid.append(col);
    }
    if (!grid.children.length)
      grid.append(element("p", "В этой выборке нет незавершённых модулей."));
  }
  for (let name of ["Все ветки", "С нуля", "База пройдена", ...routes()])
    filters.append(button(name, () => render(name)));
  render("Все ветки");
}
$("#path").onclick = roadmap;
function shuffle(list) {
  for (let i = list.length - 1; i > 0; i--) {
    let j = Math.floor(Math.random() * (i + 1));
    [list[i], list[j]] = [list[j], list[i]];
  }
  return list;
}
function setup(kind) {
  if (!state || busy) return;
  const duty = kind === "Дежурство",
    interview = kind === "Собеседование";
  show(
    kind,
    duty
      ? "Сбои HTTP-сервиса, витрины, очередей сообщений и Checkout. Смена начинается с первого оповещения. Найди причину, восстанови сервис и запиши разбор. Следующее оповещение приходит по кнопке «Далее»."
      : "Серия без повторов с секундомером и отдельными черновиками. Успешные проверки идут в общий прогресс. Переходи дальше или вернись к пропущенным через итоги.",
  );
  if (session) {
    panel.append(button("Открыть итоги текущей серии", summary, "primary"));
    return;
  }
  let form = element("div", "", "settings");
  let topic = picker([
    ["go", "Все задачи на Go"],
    ["live", "Сервисы и брокеры"],
    ...(moduleNow && !document.body.classList.contains("portal")
      ? [["here", "Текущий модуль"]]
      : []),
    ["alg", "Алгоритмы на Go"],
    ["any", "Вся программа"],
    ...tracks.filter(x=>x.key!=="algo").map((x) => ["topic:" + x.key, x.name]),
    ...state.modules.map((m) => [m.id, m.id + " · " + m.title]),
  ]);
  if (interview) topic.value = "alg";
  let pool = picker([
      ["all", "Любые"],
      ["todo", "Ещё не решал или не сдал"],
      ["failed", "Есть ошибки"],
      ["review", "Решённые"],
    ]),
    size = picker(
      (duty ? [1, 3, 5, 8, 12] : [3, 5, 10, 15]).map((n) => [n, n + " задач"]),
    ),
    blind = picker([
      ["yes", "Скрыть подсказки и ответы"],
      ["no", "С подсказками"],
    ]);
  if (!interview && !duty) blind.value = "no";
  function field(title, s) {
    let l = element("label", title);
    l.append(s);
    form.append(l);
  }
  if (!duty) {
    field("Направление", topic);
    field("Отбор", pool);
    field("Помощь", blind);
  }
  const dutyArea = picker([
    ["both", "Все инциденты"],
    ["61", "HTTP и Linux"],
    ["100", "Витрина · PostgreSQL и Redis"],
    ["74", "Kafka и RabbitMQ"],
    ["145","Checkout · тревога 503"],
  ]);
  if (duty) field("Смена", dutyArea);
  field("Размер серии", size);
  let go = button("Начать", start, "primary"),
    note = element("p", "");
  panel.append(form, note, go);
  function candidates() {
    return state.modules
      .filter((m) =>
        duty
          ? ["61", "74", "100", "145"].includes(m.id) &&
            (dutyArea.value === "both" || dutyArea.value === m.id)
          : (!m.engine || state.engine) &&
            (!m.kind || state.kind) &&
            ({
              go: m.go || m.id==="88" || m.id==="142",
              live: m.items.some((t) => t.services),
              here: m === moduleNow,
              alg: trackFor(m)?.key === "algo",
              any: true,
            }[topic.value] ||
              tracks.some(
                (g) => "topic:" + g.key === topic.value && g.ids.includes(m.id),
              ) ||
              m.id === topic.value),
      )
      .flatMap((m) => m.items)
      .filter(t=>(!duty || t.id!=="145-load") && (duty || topic.value!=="go" || t.id!=="142-rate"))
      .filter(
        (t) =>
          pool.value === "all" ||
          (pool.value === "review" && done(t)) ||
          (pool.value === "todo" && !done(t)) ||
          (pool.value === "failed" &&
            state.progress[t.id]?.[0] > (done(t) ? 1 : 0)),
      );
  }
  function refresh() {
    let count = Math.min(+size.value, candidates().length);
    go.disabled = !count;
    note.textContent =
      (count ? "В серии — " + count + ". " : "Подходящих задач нет. ") +
      (duty || state.engine ? "" : "Вложенный Docker запускается на сайте. ") +
      (duty || state.kind ? "" : "Для кластера нужен kind. ") +
      (state.reading ? "Сейчас доступно только чтение." : "");
  }
  function start() {
    let ids = shuffle(candidates())
      .slice(0, +size.value)
      .map((t) => t.id);
    transition(byID(ids[0]), {
      kind,
      start: Date.now(),
      pos: 0,
      ids,
      passed: {},
      attempts: 0,
      blind: blind.value === "yes",
    });
  }
  form.onchange = refresh;
  refresh();
  if (interview) cases();
}
$("#practice").onclick = () => setup("Практика");
$("#shift").onclick = () => setup("Дежурство");
$("#interview").onclick = () => setup("Собеседование");
const prompts = [
  [
    "Бронирование",
    "Десять клиентов одновременно покупают последний билет. Оплата иногда отвечает после таймаута.",
    "Назови точку, где принимается решение о выдаче. Как отпустить зависшую бронь?",
    "Условная запись и транзакция, срок резерва, уникальный ключ повтора, сверка платежа, компенсация, метрика просроченных броней.",
  ],
  [
    "Лента событий",
    "Публичный канал получает в тысячу раз больше подписчиков, чем обычный. Нужен быстрый первый экран.",
    "Как изменится цена записи после роста популярности?",
    "Сравни подготовку при записи и сборку при чтении, предложи гибрид. Разбери курсор по времени и ID, кеш, удаление и повтор события.",
  ],
  [
    "Вебхуки",
    "После COMMIT нужно уведомить партнёра. Его API иногда недоступен несколько часов.",
    "Что произойдёт при падении между доставкой и записью результата?",
    "Транзакционный outbox, стабильный ID, дедупликация получателем, ограничение повторов и паузы, ручное восстановление, возраст старейшего сообщения.",
  ],
  [
    "Лимит запросов",
    "Десять реплик обслуживают платных и бесплатных клиентов с разными квотами.",
    "Что делать при недоступности общего хранилища?",
    "Определи ключ и окно. Сравни token bucket и фиксированные окна. Объясни атомарность, истечение, 429, Retry-After, выбор поведения при отказе.",
  ],
  [
    "Сокращение ссылок",
    "Нужны короткие ссылки со сроком жизни. Чтений в 100 раз больше, чем созданий.",
    "Владелец отключил ссылку. Как долго возможен старый редирект?",
    "Оцени RPS и объём при явных допущениях, уникальность ключа, TTL, инвалидацию, горячие значения, выбор временного или постоянного перенаправления.",
  ],
  [
    "Экспорт данных",
    "Отчёт за год не помещается в память, а запрос клиента обрывается через минуту.",
    "Как возобновить экспорт после перезапуска?",
    "Фоновая задача и статус, снимок или версия данных, стабильная сортировка, чтение порциями, контрольная точка, ограничение параллелизма, доступ к результату и его удаление.",
  ],
  [
    "Go · зависшие горутины",
    "После отмены HTTP-запросов растёт число горутин. Воркеры пишут в общий канал.",
    "Кто закрывает канал и что произойдёт, если читатель ушёл первым?",
    "Воспроизведи отмену, посмотри стеки, проверь select с ctx.Done при отправке и чтении, единое закрытие после WaitGroup, завершение всех горутин в тесте.",
  ],
  [
    "Релиз базы",
    "В таблице миллионы строк. Нужно переименовать поле, пока одновременно работают старые и новые реплики.",
    "Как вернуть старую версию после начала записи в новый столбец?",
    "Совместимое расширение, синхронизация записи, небольшие партии переноса, сверка, переключение чтения, период отката и последующее удаление.",
  ],
  [
    "Сервис стал медленнее",
    "p95 вырос в четыре раза, CPU низкий. Запросы ждут соединение с БД.",
    "Ускорит ли сервис увеличение числа соединений вдвое?",
    "Раздели ожидание пула и выполнение запроса, посмотри блокировки и планы, утечки Rows, лимит сервера и число реплик. Сформулируй безопасный эксперимент и критерий отката.",
  ],
  [
    "Кеш каталога",
    "После одновременного истечения популярных ключей запросы перегружают БД.",
    "Как ограничишь число пересчётов, когда реплик несколько?",
    "Разброс TTL, объединение запросов в одном процессе, область действия блокировки, ограничение нагрузки, допустимая свежесть, метрика промахов.",
  ],
];
function cases() {
  panel.append(
    element("h2", "Устная часть · проектирование и диагностика"),
    element(
      "p",
      "Авторские кейсы для самопроверки. Сначала уточни ограничения и озвучь решение. Затем открой дополнительное условие. Ответ сохраняется локально, автоматической оценки нет.",
    ),
  );
  for (let [i, [name, problem, extra, review]] of prompts.entries()) {
    let d = element("section", "", "case"),
      a = element("textarea", "");
    a.placeholder = "Требования, оценка нагрузки, решение, компромиссы, отказ…";
    a.value = draftStore.getItem("oral-" + i) || "";
    a.oninput = () => draftStore.setItem("oral-" + i, a.value);
    d.append(
      element("h3", name),
      element("p", problem),
      a,
      box("Уточнение интервьюера", extra),
      box("Сверить ход рассуждений", review),
    );
    panel.append(d);
  }
}
const probes = {
  keycloak:
    "curl -fsS http://127.0.0.1:8080/realms/forge/.well-known/openid-configuration | jq '{issuer,token_endpoint,introspection_endpoint}'",
  kafka:
    "127.0.0.1:9092 · Kafka API\nВ кодовых задачах — go test -v. В дежурстве — ./inspect",
  rabbit:
    "127.0.0.1:5672 · AMQP\ncurl -su guest:guest http://127.0.0.1:15672/api/queues | jq '.[ ] | {name, messages_ready, messages_unacknowledged}'",
  signals: "curl -s http://127.0.0.1:9090/api/v1/alerts | jq .",
  alerts: "curl -s http://127.0.0.1:9193/api/v2/alerts | jq .",
  loki: "curl -s http://127.0.0.1:3100/loki/api/v1/labels | jq .",
  prom: "curl -s http://127.0.0.1:8088/metrics\ncurl -sG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up' | jq .",
  grafana: "curl -su admin:localforge http://127.0.0.1:3000/api/search | jq .",
  k6: "/tmp/k6 run --no-usage-report load.js\ntail access.log",
  jaeger: "go test -v\ncurl -s http://127.0.0.1:16686/api/services | jq .",
};
async function inspectLab() {
  if (!run || busy) return;
  const key = run;
  show("Стенд", "Читаю состояние контейнеров…");
  try {
    const res = await fetch("/overview/" + item.id, {
      method: "POST",
      headers: { "X-Forge": state.token, "X-Run": key },
    });
    const data = await res.json();
    if (!res.ok) throw Error(data.error || "Стенд недоступен");
    if (key !== run || !modal.open) return;
    show(
      "Стенд · " + item.title,
      "Снимок Docker на " +
        new Date().toLocaleTimeString("ru-RU") +
        ". Статус процесса не гарантирует готовность сервиса. Команды для дополнительной проверки выполняй в терминале этой задачи.",
    );
    for (let c of data.containers) {
      let card = element("div", "", "unit");
      card.append(
        element("strong", c.image || c.name),
        element("span", c.status, c.status === "running" ? "ok" : "off"),
        element(
          "small",
          c.name +
            (c.started
              ? " · " + new Date(c.started).toLocaleTimeString("ru-RU")
              : ""),
        ),
      );
      panel.append(card);
    }
    if (item.services?.includes("k6"))
      panel.append(
        element(
          "p",
          "Исполняемый файл k6 взят из образа grafana/k6 и работает внутри основного контейнера.",
        ),
      );
    let cmds = moduleNow.capstone ? ["./inspect", "curl -s http://127.0.0.1:8088/metrics | grep ^checkout_",probes.signals,probes.alerts,probes.loki] :
      (item.services || []).map((k) => probes[k]);
    if (moduleNow.env === "pg" || moduleNow.env === "both")
      cmds.push("pg_isready");
    if (item.kind) cmds.push("kubectl get deploy,rs,pods,svc");
    if (cmds.length)
      panel.append(element("pre", cmds.join("\n\n"), "commands"));
    panel.append(button("Обновить", inspectLab, "primary"));
  } catch (e) {
    if (key === run && modal.open) show("Стенд", e.message);
  }
}
$("#overview").onclick = inspectLab;
