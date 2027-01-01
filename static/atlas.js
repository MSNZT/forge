"use strict";
const $ = (s) => document.querySelector(s),
  el = (tag, txt, c) => {
    const a = document.createElement(tag);
    a.textContent = txt;
    a.className = c || "";
    return a;
  };
const config = {
  brackets: [
    "Скобки · стек",
    "([{}])",
    "O(n)",
    "Храним ожидаемые закрытия. Правый край — вершина. Сначала предскажи следующий шаг, затем нажми «Шаг».",
    "Сравни ()) и ()(. На каком шаге можно доказать ошибку?",
  ],
  balance: [
    "Баланс круглых скобок",
    "())",
    "O(n)",
    "Каждое открытие прибавляет 1, закрытие вычитает 1. Баланс не может стать отрицательным.",
    "Что не так со строкой )(, если итоговый баланс нулевой?",
  ],
  linear: [
    "Линейный поиск · ищем 7",
    "3 2 7 9 7",
    "O(n)",
    "Слева от текущей позиции совпадений пока нет.",
    "Сколько сравнений нужно, если 7 нет?",
  ],
  max: [
    "Максимум префикса",
    "-3 -8 -2 -5",
    "O(n)",
    "Лучший ответ относится только к уже просмотренной части.",
    "Почему старт с нуля испортит этот пример?",
  ],
  prefix: [
    "Префиксные суммы",
    "4 -2 7 3",
    "O(n)",
    "P[0] равен 0. Новый префикс — старый плюс только что прочитанное число.",
    "Какие два префикса нужно вычесть для [1,3)?",
  ],
  kadane: [
    "Максимальный отрезок",
    "4 -7 3 5 -2 1",
    "O(n)",
    "Сравни продление и новый старт. Отдельно запоминай лучший итог на всём пути.",
    "Попробуй массив только из отрицательных чисел.",
  ],
  hash: [
    "Множество · первый повтор",
    "8 2 5 2 8",
    "O(n) в среднем",
    "Проверяем наличие до вставки текущего значения.",
    "Что изменится при вставке до проверки?",
  ],
  pair: [
    "Два числа · сумма 10",
    "3 4 5 7",
    "O(n) в среднем",
    "Для текущего x ищем 10 − x среди уже встреченных ключей.",
    "Сравни 5 и 5 5. Почему одной пятёрки мало?",
  ],
  pointers: [
    "Два указателя · сумма 11",
    "1 3 4 8 11",
    "O(n)",
    "Нужен отсортированный массив. Слишком малая сумма исключает левый элемент, слишком большая — правый.",
    "Почему исключение корректно только для отсортированного массива?",
  ],
  window: [
    "Окно · максимум суммы трёх",
    "1 5 2 8 1 4",
    "O(n)",
    "Одно число покидает окно, другое входит. Остальная часть суммы уже посчитана.",
    "Какие два значения меняют сумму при сдвиге?",
  ],
  shrink: [
    "Сжимаем окно · сумма ≥ 7",
    "2 3 1 2 4 3",
    "O(n)",
    "Все числа положительны. Сокращаем слева, пока набирается нужная сумма.",
    "Что нарушится при отрицательном первом числе?",
  ],
  mono: [
    "Стек · следующий больший",
    "2 2 1 4 3",
    "O(n)",
    "Храним индексы без ответа. Новое число закрывает все меньшие вершины подряд.",
    "Почему равный элемент оставляем в стеке?",
  ],
  fifo: [
    "Очередь FIFO",
    "3 5 0 1 0 0 0",
    "O(n)",
    "Ненулевое число приходит справа. Ноль обслуживает первого слева.",
    "Что выдаст стек вместо очереди?",
  ],
  deque: [
    "Дек · максимум из трёх",
    "1 3 -1 -3 5 3 6 7",
    "O(n)",
    "Храним индексы кандидатов. Устаревший уходит слева, заведомо более слабые — справа.",
    "Почему правый меньший кандидат больше никогда не выиграет?",
  ],
  list: [
    "Разворот связного списка",
    "1 2 3 4",
    "O(n)",
    "Перед заменой Next сохрани ссылку на остаток. Уже развёрнутая часть начинается с prev.",
    "Как потерять хвост единственным неверным присваиванием?",
  ],
  heap: [
    "Минимальная куча · вставка",
    "8 4 7 1 5 3",
    "O(n log n)",
    "Добавляй листья по одному. При нарушении порядка меняй ребёнка с родителем.",
    "Должны ли элементы одного уровня быть отсортированы?",
  ],
  lru: [
    "Кеш LRU · два места",
    "1 2 1 3 4 1",
    "O(1) на доступ*",
    "Слева самый свежий ключ. Попадание переносит его в начало. *В среднем при реализации через карту и список.",
    "Почему обращение к 1 защищает его от первого вытеснения?",
  ],
  binary: [
    "Бинарный поиск · первый ≥ 4",
    "2 4 4 9 10",
    "O(log n)",
    "Синий диапазон [l,r) ещё не разобран. Зелёная позиция — текущая середина.",
    "Что вернётся, если все значения меньше четырёх?",
  ],
  insert: [
    "Сортировка вставками",
    "4 2 7 1 5",
    "O(n²) в худшем",
    "Каждая итерация вставляет число в уже отсортированный префикс.",
    "На каком входе нет ни одного обмена?",
  ],
  merge: [
    "Сортировка слиянием",
    "7 2 5 1 3 8",
    "O(n log n)",
    "Сливаем упорядоченные блоки длины 1, затем 2, затем 4 и так далее.",
    "Почему при равенстве берём элемент левого блока?",
  ],
  partition: [
    "Разбиение · опора 4",
    "4 2 1 4 3 7",
    "O(n)",
    "Зелёный префикс содержит только числа меньше 4. Сортировать весь массив не нужно.",
    "Где окажутся числа, равные опоре?",
  ],
  inorder: [
    "Дерево · симметричный обход",
    "",
    "O(n)",
    "Порядок действий — левое поддерево, текущий ключ, правое поддерево.",
    "В каком случае список значений получится отсортированным?",
  ],
  bfs: [
    "Поиск в ширину · BFS",
    "",
    "O(V + E)",
    "Открываем соседей по слоям и отмечаем при добавлении. Слева в очереди следующий узел.",
    "Почему первый путь в таком графе кратчайший?",
  ],
  dfs: [
    "Поиск в глубину · DFS",
    "",
    "O(V + E)",
    "Опускаемся в первый непосещённый узел. После исчерпания соседей возвращаемся.",
    "Какие узлы ещё лежат на пути в момент посещения D?",
  ],
  topo: [
    "Зависимости · алгоритм Кана",
    "",
    "O(V + E)",
    "Число под вершиной — оставшиеся зависимости. В очередь попадают только готовые.",
    "Почему D ждёт сразу две вершины?",
  ],
  dijkstra: [
    "Дейкстра · кратчайший путь",
    "",
    "O(V² + E)",
    "Числа на рёбрах — веса. Под узлом видна текущая цена от A. Фиксируем ближайший неразобранный узел.",
    "Почему путь до B улучшится после посещения C?",
  ],
  dsu: [
    "DSU · объединение компонент",
    "",
    "O(α(n)) аморт.*",
    "Под узлом показан представитель множества. *При сжатии путей и объединении по размеру.",
    "Почему ребро внутри компоненты не меняет их количество?",
  ],
  interval: [
    "Интервалы · выбор по окончанию",
    "",
    "O(n log n)",
    "В порядке завершения выбираем совместимые интервалы [l,r). Начало ровно в момент окончания допустимо.",
    "При какой постановке ранний финиш перестанет быть оптимальным?",
  ],
  stairs: [
    "Динамика · лестница",
    "7",
    "O(n)",
    "Последний шаг имеет длину 1 или 2. Суммируем число способов добраться до предшествующих ступеней.",
    "Почему для нулевой ступени задан один способ?",
  ],
  coins: [
    "Динамика · монеты для суммы 6",
    "1 3 4",
    "O(6 × m)",
    "Для каждой суммы проверяем все возможные последние монеты. Знак ∞ обозначает недостижимое состояние.",
    "Сравни с жадным выбором монет 4,1,1.",
  ],
  bag: [
    "Рюкзак · каждый предмет один раз",
    "",
    "O(n × W)",
    "Вместимость 5. Пары (вес, выгода) равны (2,3), (3,4), (4,6). Каждый ряд обновляем с конца.",
    "Какой предмет можно было бы взять дважды при проходе слева направо?",
  ],
  lis: [
    "Динамика · длина LIS",
    "10 9 2 5 3 7 1 8",
    "O(n log n)",
    "Храним наименьший возможный последний элемент для каждой длины. Эта таблица не обязана сама быть подпоследовательностью.",
    "Почему замена хвоста на меньший полезна будущим элементам?",
  ],
  edit: [
    "Редакционное расстояние",
    "кот кит",
    "O(n × m)",
    "Слева удаление или вставка, сверху другая из этих операций, по диагонали совпадение или замена.",
    "Какие значения лежат в начальной строке и начальном столбце?",
  ],
};
const range = (l, r) =>
  Array.from({ length: Math.max(0, r - l) }, (_, i) => l + i);
const row = (label, items, hot = [], good = [], bad = []) => ({
  label,
  items: Array.from(items),
  hot: [...hot],
  good: [...good],
  bad: [...bad],
});
function trace(k, input) {
  const frames = [],
    add = (comment, ...rows) =>
      frames.push({ comment, rows: structuredClone(rows) }),
    err = (s) => {
      throw Error(s);
    };
  const a = input.trim() ? input.trim().split(/\s+/).map(Number) : [],
    n = a.length;
  if (["brackets", "balance"].includes(k)) {
    const st = [],
      close = { "(": ")", "[": "]", "{": "}" },
      s = [...input],
      simple = k === "balance";
    if (s.length > 20 || s.some((x) => !(simple ? "()" : "()[]{}").includes(x)))
      err("Нужны только скобки, до 20 символов.");
    const step = (i, msg, bad = false) =>
      add(
        msg,
        row(
          "Вход",
          s,
          i >= 0 && !bad ? [i] : [],
          range(0, Math.max(0, i)),
          bad ? [i] : [],
        ),
        row(
          simple ? "Баланс" : "Стек ожиданий · вершина справа",
          simple ? [st.length] : st,
          [],
          [],
          bad && st.length ? [st.length - 1] : [],
        ),
      );
    step(
      -1,
      "Начинаем с пустого стека. Как изменится состояние после первого символа?",
    );
    for (let i = 0; i < s.length; i++) {
      let c = s[i];
      if (close[c]) {
        st.push(close[c]);
        step(
          i,
          "Открыли " +
            c +
            ". " +
            (simple
              ? "Баланс увеличился на один."
              : "Добавляем ожидаемую " + close[c] + " справа."),
        );
      } else if (!st.length) {
        step(
          i,
          "Ошибка на позиции " +
            (i + 1) +
            ". Стек пуст, для " +
            c +
            " нет открытия.",
          true,
        );
        return frames;
      } else if (st.at(-1) !== c) {
        step(
          i,
          "Ошибка. На вершине ожидали " + st.at(-1) + ", пришла " + c + ".",
          true,
        );
        return frames;
      } else {
        st.pop();
        step(
          i,
          "Пара закрыта. " +
            (st.length
              ? "Осталось открытий — " + st.length + "."
              : "Сейчас стек пуст. Проверяем оставшийся ввод."),
        );
      }
    }
    step(
      s.length,
      st.length
        ? "Конец ввода. Остались незакрытые скобки, результат false."
        : "Конец ввода, стек пуст. Результат true.",
      !!st.length,
    );
    return frames;
  }
  if (!config[k][1] && k !== "bag") return graphs(k);
  if (k === "edit") {
    const words = input.trim().split(/\s+/);
    if (words.length !== 2 || words.some((w) => [...w].length > 7))
      err("Введи два слова до 7 букв через пробел.");
    const [x, y] = words.map((w) => [...w]),
      p = range(0, x.length + 1).map((i) =>
        range(0, y.length + 1).map((j) => (i && j ? "·" : i + j)),
      );
    const snap = (i, j, msg) =>
      add(
        msg,
        row("Второе слово", ["", "∅", ...y]),
        ...p.map((w, h) =>
          row(
            "",
            [x[h - 1] || "∅", ...w],
            i === h ? [j + 1] : [],
            h === i - 1 ? [j, j + 1] : h === i && j ? [j] : [],
          ),
        ),
      );
    snap(0, 0, "Границы — стоимость создания строки из пустой.");
    for (let i = 1; i <= x.length; i++)
      for (let j = 1; j <= y.length; j++) {
        let v = +(x[i - 1] !== y[j - 1]);
        p[i][j] = Math.min(
          p[i - 1][j] + 1,
          p[i][j - 1] + 1,
          p[i - 1][j - 1] + v,
        );
        snap(
          i,
          j,
          x[i - 1] +
            " и " +
            y[j - 1] +
            ". Цена замены " +
            v +
            ". Минимум для префиксов — " +
            p[i][j] +
            ".",
        );
      }
    return frames;
  }
  if (k === "bag") {
    let p = Array(6).fill(0);
    for (const [w, v] of [
      [2, 3],
      [3, 4],
      [4, 6],
    ])
      for (let b = 5; b >= w; b--) {
        let old = p[b],
          z = p[b - w] + v;
        p[b] = Math.max(old, z);
        add(
          "Предмет (" +
            w +
            ", " +
            v +
            "). Для бюджета " +
            b +
            " выбираем максимум из " +
            old +
            " и " +
            z +
            ".",
          row("Вместимость", range(0, 6), [b]),
          row("Лучшая выгода", p, [b], [b - w]),
        );
      }
    return frames;
  }
  if (!n || n > 14 || a.some((x) => !Number.isInteger(x) || Math.abs(x) > 99))
    err("Введи от 1 до 14 целых чисел от −99 до 99.");
  if (["binary", "pointers"].includes(k) && a.some((x, i) => i && a[i - 1] > x))
    err("Нужен неубывающий массив. Исправь порядок.");
  if (["window", "deque"].includes(k) && n < 3)
    err("Окно имеет размер 3. Добавь элементы.");
  if (["shrink", "coins"].includes(k) && a.some((x) => x < 1))
    err("В этом алгоритме нужны положительные значения.");
  const src = (i) => row("Вход · индекс " + i, a, [i]),
    end = (msg, r) => add(msg, r || row("Вход", a));
  if (k === "stairs") {
    if (n !== 1 || a[0] < 0 || a[0] > 14)
      err("Задай одно число ступеней от 0 до 14.");
    const p = [1];
    add("Остаться на месте можно одним способом.", row("Число способов", p));
    for (let i = 1; i <= a[0]; i++) {
      p[i] = p[i - 1] + (p[i - 2] || 0);
      add(
        "Ступень " + i + ". Получаем " + p[i] + " способов.",
        row("Ступени", range(0, i + 1)),
        row("Число способов", p, [i], [i - 1, i - 2]),
      );
    }
    return frames;
  }
  let l = 0,
    r = n - 1,
    s = 0,
    b = -Infinity,
    q = [],
    m = new Map(),
    res = [];
  if (k === "binary") {
    r = n;
    while (l < r) {
      let i = l + Math.floor((r - l) / 2);
      add(
        "[" +
          l +
          ", " +
          r +
          ") · индекс " +
          i +
          ". " +
          a[i] +
          (a[i] < 4
            ? " < 4, исключаем левую часть вместе с серединой."
            : " ≥ 4, середина ещё может быть ответом."),
        row("Индексы", range(0, n)),
        row("Массив", a, range(l, r), [i]),
      );
      if (a[i] < 4) l = i + 1;
      else r = i;
    }
    end(
      "Граница найдена. Индекс " +
        l +
        (l === n ? " находится за массивом." : "."),
      row("Массив", a, [], [l]),
    );
    return frames;
  }
  if (k === "pointers") {
    while (l < r) {
      let v = a[l] + a[r];
      add(
        a[l] +
          " + " +
          a[r] +
          " = " +
          v +
          (v === 11
            ? ". Пара найдена."
            : v < 11
              ? ". Сдвигаем левую границу."
              : ". Сдвигаем правую границу."),
        row("Кандидаты", a, [l, r], v === 11 ? [l, r] : []),
      );
      if (v === 11) return frames;
      if (v < 11) l++;
      else r--;
    }
    end("Указатели встретились. Пары нет.");
    return frames;
  }
  if (k === "coins") {
    let p = [0, ...Array(6).fill(Infinity)];
    for (let i = 1; i <= 6; i++)
      for (let j = 0; j < a.length; j++) {
        let v = a[j];
        if (v <= i) p[i] = Math.min(p[i], p[i - v] + 1);
        add(
          "Сумма " +
            i +
            ", номинал " +
            v +
            (v > i
              ? " слишком велик."
              : ". Текущий минимум — " +
                (p[i] === Infinity ? "∞" : p[i]) +
                "."),
          src(j),
          row("Суммы", range(0, 7)),
          row(
            "Минимум монет",
            p.map((v) => (v === Infinity ? "∞" : v)),
            [i],
            [i - v],
          ),
        );
      }
    return frames;
  }
  if (k === "merge") {
    add("Каждый отдельный элемент уже отсортирован.", row("Вход", a));
    for (let size = 1; size < n; size *= 2)
      for (let i = 0; i < n - size; i += 2 * size) {
        let x = a.slice(i, i + size),
          y = a.slice(i + size, i + 2 * size),
          z = [];
        while (x.length || y.length)
          z.push(
            !y.length || (x.length && x[0] <= y[0]) ? x.shift() : y.shift(),
          );
        a.splice(i, z.length, ...z);
        add(
          "Слили два соседних блока длиной до " + size + ".",
          row("Промежуточный результат", a, [], range(i, i + z.length)),
        );
      }
    return frames;
  }
  if (k === "list") {
    add("prev пуст. Читаем голову исходного списка.", row("Остаток", a));
    for (let i = 0; i < n; i++) {
      q.unshift(a[i]);
      add(
        "Сохраняем следующий узел и разворачиваем связь у " + a[i] + ".",
        row("prev → " + q.join(" → ") + " → nil", q, [0]),
        row("Остаток", a.slice(i + 1)),
      );
    }
    return frames;
  }
  const mono = Array(n).fill("·");
  for (let i = 0; i < n; i++) {
    let v = a[i],
      f = src(i);
    if (k === "linear") {
      add(
        v === 7
          ? "Первое вхождение по индексу " + i + "."
          : v + " не равно 7." + (i === n - 1 ? " Ответ −1." : ""),
        f,
      );
      if (v === 7) break;
    }
    if (k === "max") {
      b = Math.max(b, v);
      add(
        "Максимум рассмотренного префикса — " + b + ".",
        f,
        row("Лучший кандидат", [b]),
      );
    }
    if (k === "prefix") {
      if (!i) q.push(0);
      s += v;
      q.push(s);
      add(
        q.at(-2) + " + (" + v + ") = " + s,
        f,
        row("Префиксные суммы", q, [i + 1]),
      );
    }
    if (k === "kadane") {
      s = i ? Math.max(s + v, v) : v;
      b = Math.max(b, s);
      add(
        "Заканчивается здесь — " + s + ". Лучший ответ до сих пор — " + b + ".",
        f,
        row("Текущая и лучшая суммы", [s, b], [0], [1]),
      );
    }
    if (k === "hash" || k === "pair") {
      let want = k === "hash" ? v : 10 - v,
        found = m.has(want);
      if (!found && !m.has(v)) m.set(v, i);
      add(
        "Ищем " +
          want +
          (found
            ? ". Нашли индексы " + m.get(want) + " и " + i + "."
            : ". Запоминаем " +
              v +
              "." +
              (i === n - 1 ? " Совпадений нет." : "")),
        f,
        row(
          "Значение → первый индекс",
          [...m].map(([x, y]) => x + " → " + y),
        ),
      );
      if (found) break;
    }
    if (k === "window") {
      s += v - (a[i - 3] || 0);
      if (i >= 2) b = Math.max(s, b);
      add(
        i < 2
          ? "Заполняем первое окно."
          : "Текущая сумма " + s + ", лучшая " + b + ".",
        row("Окно размера 3", a, range(Math.max(0, i - 2), i + 1)),
      );
    }
    if (k === "shrink") {
      s += v;
      add(
        "Добавили " + v + ". Сумма " + s + ".",
        row("Окно", a, range(l, i + 1)),
      );
      while (s >= 7) {
        b = b < 0 ? i - l + 1 : Math.min(b, i - l + 1);
        add(
          "Достигли 7. Лучшая длина " + b + ". Убираем " + a[l] + " слева.",
          row("Окно", a, range(l, i + 1), [l]),
        );
        s -= a[l++];
      }
      if (i === n - 1) end("Ответ — " + Math.max(0, b) + ".");
    }
    if (k === "mono") {
      while (q.length && a[q.at(-1)] < v) {
        let j = q.pop();
        mono[j] = i;
        add(
          "Для " +
            a[j] +
            " по индексу " +
            j +
            " ответ найден — индекс " +
            i +
            ".",
          f,
          row("Стек индексов", q),
          row("Ответ", mono, [], [j]),
        );
      }
      q.push(i);
      add(
        "Запомнили индекс " + i + ".",
        f,
        row("Стек индексов", q),
        row("Ответ", mono),
      );
      if (i === n - 1)
        end(
          "Оставшимся индексам присваиваем −1.",
          row(
            "Ответ",
            mono.map((x) => (x === "·" ? -1 : x)),
          ),
        );
    }
    if (k === "fifo") {
      if (v) q.push(v);
      else if (q.length) res.push(q.shift());
      add(
        v ? "В очередь пришёл " + v + "." : "Команда обслуживания.",
        f,
        row("Очередь", q, [0]),
        row("Обслужены", res),
      );
    }
    if (k === "deque") {
      if (q[0] <= i - 3) q.shift();
      while (q.length && a[q.at(-1)] <= v) q.pop();
      q.push(i);
      if (i >= 2) res.push(a[q[0]]);
      add(
        "Индексы кандидатов — " + q.join(", ") + ".",
        row("Окно", a, range(Math.max(0, i - 2), i + 1), [q[0]]),
        row(
          "Значения в деке",
          q.map((j) => a[j]),
        ),
        row("Максимумы", res),
      );
    }
    if (k === "lru") {
      let j = q.indexOf(v);
      if (j >= 0) q.splice(j, 1);
      q.unshift(v);
      if (q.length > 2) res.push(q.pop());
      add(
        j >= 0
          ? "Попадание. Поднимаем ключ в начало."
          : "Промах. Помещаем ключ в начало.",
        f,
        row("Свежий → старый", q, [0]),
        row("Вытеснены", res),
      );
    }
    if (k === "heap") {
      q.push(v);
      let j = i;
      add(
        "Добавили новый лист " + v + ".",
        f,
        row("Куча в массиве", q, [j]),
        heapGraph(q, j),
      );
      while (j > 0) {
        let p = (j - 1) >> 1;
        if (q[p] <= q[j]) break;
        [q[p], q[j]] = [q[j], q[p]];
        add(
          "Меняем индексы " + j + " и " + p + ".",
          row("Куча в массиве", q, [p, j]),
          heapGraph(q, p),
        );
        j = p;
      }
    }
    if (k === "insert") {
      let j = i;
      while (j && a[j - 1] > a[j]) {
        [a[j], a[j - 1]] = [a[j - 1], a[j]];
        add("Сдвигаем большее число вправо.", row("Вставки", a, [j - 1, j]));
        j--;
      }
      add(
        "Первые " + (i + 1) + " элементов упорядочены.",
        row("Префикс", a, [], range(0, i + 1)),
      );
    }
    if (k === "partition") {
      if (v < 4) {
        [a[l], a[i]] = [a[i], a[l]];
        l++;
      }
      add(
        "Меньше 4 уже найдено " + l + ".",
        row("Разбиение", a, [i], range(0, l)),
      );
    }
    if (k === "lis") {
      let j = 0,
        r = q.length;
      while (j < r) {
        let mid = (j + r) >> 1;
        if (q[mid] < v) j = mid + 1;
        else r = mid;
      }
      q[j] = v;
      add(
        "Помещаем " +
          v +
          " на позицию " +
          j +
          ". Текущая длина " +
          q.length +
          ".",
        f,
        row("Минимальные хвосты", q, [j]),
      );
    }
  }
  return frames;
}
function heapGraph(q, j) {
  const xy = q.map((_, i) => {
    let l = Math.floor(Math.log2(i + 1)),
      w = 560 / 2 ** l;
    return [(i + 1 - 2 ** l + 0.5) * w, 25 + 56 * l];
  });
  return {
    xy,
    edges: q.slice(1).map((_, i) => [i >> 1, i + 1]),
    labels: q,
    active: j,
    done: [],
  };
}
function graphs(k) {
  let frames = [],
    xy = [
      [60, 115],
      [195, 35],
      [195, 185],
      [345, 115],
      [500, 115],
    ],
    edges = [
      [0, 1],
      [0, 2],
      [1, 3],
      [2, 3],
      [3, 4],
    ],
    labels = [..."ABCDE"],
    done = [],
    q = [],
    sub = [],
    directed = true;
  function snap(comment, active = -1, ...rows) {
    frames.push(
      structuredClone({
        comment,
        rows: [{ xy, edges, labels, active, done, sub, directed }, ...rows],
      }),
    );
  }
  const names = (q) => q.map((v) => labels[v]);
  if (k === "interval") {
    let a = [
        [1, 4],
        [2, 5],
        [4, 8],
        [6, 9],
        [8, 10],
      ],
      end = 0,
      ok = [];
    for (let i = 0; i < a.length; i++) {
      let [l, r] = a[i],
        yes = l >= end;
      if (yes) {
        ok.push(i);
        end = r;
      }
      frames.push({
        comment:
          (yes ? "Берём " : "Пропускаем ") +
          "[" +
          l +
          ", " +
          r +
          "). Выбрано " +
          ok.length +
          ".",
        rows: a.map(([l, r], j) =>
          row(
            "[" + l + ", " + r + ")",
            range(1, 10).map((i) => (i >= l && i < r ? i : "·")),
            j === i ? range(l - 1, r - 1) : [],
            ok.includes(j) ? range(l - 1, r - 1) : [],
            j <= i && !ok.includes(j) ? range(l - 1, r - 1) : [],
          ),
        ),
      });
    }
    return frames;
  }
  if (k === "inorder") {
    xy = [
      [280, 30],
      [160, 110],
      [400, 110],
      [80, 190],
      [235, 190],
    ];
    labels = [8, 3, 10, 1, 6];
    edges = [
      [0, 1],
      [0, 2],
      [1, 3],
      [1, 4],
    ];
    function walk(i) {
      if (i >= 5) return;
      snap(
        "Входим в узел " + labels[i] + ". Сначала влево.",
        i,
        row("Вывод", names(done)),
      );
      walk(2 * i + 1);
      done.push(i);
      snap(
        "Записываем " + labels[i] + ", затем вправо.",
        i,
        row("Вывод", names(done)),
      );
      walk(2 * i + 2);
    }
    walk(0);
    snap("Все ключи в порядке возрастания.", -1, row("Вывод", names(done)));
    return frames;
  }
  if (k === "dsu") {
    directed = false;
    edges = [];
    let p = [0, 1, 2, 3, 4],
      sizes = [1, 1, 1, 1, 1];
    function find(i) {
      if (p[i] !== i) p[i] = find(p[i]);
      return p[i];
    }
    sub = names(p);
    snap("Пять независимых компонент.");
    for (let [a, b] of [
      [0, 1],
      [2, 3],
      [0, 2],
      [1, 3],
      [3, 4],
    ]) {
      edges.push([a, b]);
      let x = find(a),
        y = find(b);
      if (sizes[x] < sizes[y]) [x, y] = [y, x];
      if (x !== y) {
        p[y] = x;
        sizes[x] += sizes[y];
      }
      sub = names(p.map((_, i) => find(i)));
      snap(
        labels[a] +
          " и " +
          labels[b] +
          (x === y ? " уже связаны." : " объединены.") +
          " Компонент осталось " +
          new Set(sub).size +
          ".",
        b,
      );
    }
    return frames;
  }
  if (k === "dijkstra") {
    edges = [
      [0, 1, 9],
      [0, 2, 2],
      [2, 1, 3],
      [1, 3, 1],
      [2, 3, 8],
      [3, 4, 2],
    ];
    sub = [0, Infinity, Infinity, Infinity, Infinity];
    snap("Старт A. Недостигнутые вершины имеют расстояние ∞.");
    while (done.length < 5) {
      let v = range(0, 5)
        .filter((i) => !done.includes(i))
        .sort((a, b) => sub[a] - sub[b])[0];
      done.push(v);
      snap("Фиксируем " + labels[v] + " с ценой " + sub[v] + ".", v);
      for (let [a, b, w] of edges)
        if (a === v && sub[b] > sub[a] + w) {
          sub[b] = sub[a] + w;
          snap(
            "Улучшаем " +
              labels[b] +
              " через " +
              labels[a] +
              ". Новая цена " +
              sub[b] +
              ".",
            b,
          );
        }
    }
    return frames;
  }
  const next = (i) => edges.filter((e) => e[0] === i).map((e) => e[1]);
  if (k === "dfs") {
    function dfs(i) {
      if (done.includes(i)) return;
      done.push(i);
      q.push(i);
      snap(
        "Входим в " + labels[i] + ".",
        i,
        row("Путь", names(q)),
        row("Посещены", names(done)),
      );
      for (const v of next(i)) dfs(v);
      q.pop();
      snap(
        "Возвращаемся из " + labels[i] + ".",
        q.at(-1),
        row("Путь", names(q)),
        row("Посещены", names(done)),
      );
    }
    dfs(0);
    return frames;
  }
  const topo = k === "topo";
  sub = topo
    ? labels.map((_, i) => edges.filter((e) => e[1] === i).length)
    : [0, "·", "·", "·", "·"];
  q = [0];
  snap("Начинаем с A.", 0, row("Очередь", names(q)));
  while (q.length) {
    let u = q.shift();
    done.push(u);
    for (let v of next(u)) {
      if (topo) {
        if (--sub[v] === 0) q.push(v);
      } else if (sub[v] === "·") {
        sub[v] = sub[u] + 1;
        q.push(v);
      }
    }
    snap(
      "Обработали " +
        labels[u] +
        (q.length
          ? ". Следующая вершина " + labels[q[0]] + "."
          : ". Очередь опустела."),
      u,
      row("Очередь", names(q)),
      row("Порядок", names(done)),
    );
  }
  return frames;
}
function diagram(g) {
  const ns = "http://www.w3.org/2000/svg",
    node = (name, attrs, txt) => {
      const s = document.createElementNS(ns, name);
      for (const [k, v] of Object.entries(attrs)) s.setAttribute(k, v);
      if (txt != null) s.textContent = txt;
      return s;
    };
  const svg = node("svg", {
    viewBox: "0 0 560 245",
    "aria-label": "Состояние структуры данных",
  });
  for (let [a, b, w] of g.edges) {
    let [x, y] = g.xy[a],
      [u, v] = g.xy[b],
      d = Math.hypot(u - x, v - y),
      dx = (u - x) / d,
      dy = (v - y) / d,
      X = u - 21 * dx,
      Y = v - 21 * dy;
    const stroke = g.active === a ? "#305be4" : "#91a7c7";
    svg.append(
      node("line", { x1: x, y1: y, x2: X, y2: Y, stroke, "stroke-width": 2.3 }),
    );
    if (g.directed)
      svg.append(
        node("polygon", {
          fill: stroke,
          points: [
            X,
            Y,
            X - 10 * dx + 5 * dy,
            Y - 10 * dy - 5 * dx,
            X - 10 * dx - 5 * dy,
            Y - 10 * dy + 5 * dx,
          ].join(" "),
        }),
      );
    if (w != null)
      svg.append(
        node(
          "text",
          {
            x: (x + u) / 2 + 12 * dy,
            y: (y + v) / 2 - 12 * dx,
            fill: "#42516a",
          },
          w,
        ),
      );
  }
  g.xy.forEach(([x, y], i) => {
    let active = g.active === i;
    svg.append(
      node("circle", {
        cx: x,
        cy: y,
        r: 20,
        fill: active ? "#295ae4" : g.done.includes(i) ? "#a6efd4" : "#e6edf7",
      }),
      node("text", { x, y, fill: active ? "white" : "#152842" }, g.labels[i]),
    );
    if (g.sub)
      svg.append(
        node(
          "text",
          { x: x - 21, y: y + 30, fill: "#143897" },
          g.sub[i] === Infinity ? "∞" : g.sub[i],
        ),
      );
  });
  return svg;
}
if (typeof document !== "undefined") {
  let frames = [],
    pos = 0,
    timer;
  const algo = $("#algo"),
    data = $("#data"),
    fig = $("#figure");
  for (let [k, c] of Object.entries(config)) {
    const o = el("option", c[0]);
    o.value = k;
    algo.append(o);
  }
  function stop() {
    clearInterval(timer);
    timer = null;
    $("#play").textContent = "▶ Пуск";
  }
  function render(i) {
    pos = Math.max(0, Math.min(frames.length - 1, i));
    if (pos === frames.length - 1) stop();
    const f = frames[pos];
    if (!f) return;
    $("#comment").textContent = f.comment;
    $("#count").textContent = pos + 1 + " / " + frames.length;
    $("#slider").value = pos;
    $("#prev").disabled = !pos;
    $("#next").disabled = pos >= frames.length - 1;
    const blocks = f.rows.map((r) => {
      if (r.xy) return diagram(r);
      const box = el("div", ""),
        strip = el("div", "", r.label.startsWith("Стек") ? "row stack" : "row");
      if (r.label) box.append(el("div", r.label, "label"));
      box.append(strip);
      r.items.forEach((v, j) =>
        strip.append(
          el(
            "span",
            v,
            "cell " +
              (r.bad.includes(j)
                ? "bad"
                : r.good.includes(j)
                  ? "matched"
                  : r.hot.includes(j)
                    ? "active"
                    : ""),
          ),
        ),
      );
      return box;
    });
    fig.replaceChildren(...blocks);
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
      for (const e of fig.querySelectorAll('.active,circle[fill="#295ae4"]'))
        e.animate(
          [
            { opacity: 0.55, transform: "translateY(4px)" },
            { opacity: 1, transform: "translateY(0px)" },
          ],
          { duration: 250 },
        );
  }
  function run() {
    stop();
    try {
      frames = trace(algo.value, data.value);
      $("#slider").max = frames.length - 1;
      render(0);
      $("#play").disabled = frames.length < 2;
    } catch (e) {
      frames = [];
      fig.replaceChildren(el("p", e.message));
      $("#comment").textContent = "Исправь входные данные и нажми «Показать».";
      $("#count").textContent = "";
      for (const id of ["play", "next", "prev"]) $("#" + id).disabled = true;
    }
  }
  function change() {
    const k = algo.value,
      c = config[k];
    $("#concept").textContent = c[3];
    $("#question").textContent = c[4];
    $("#complexity").textContent = c[2];
    data.value = c[1];
    $("form").hidden = !c[1];
    $("#prompt").textContent = ["balance", "brackets"].includes(k)
      ? "Своя последовательность"
      : k === "edit"
        ? "Два слова"
        : k === "stairs"
          ? "Число ступеней"
          : "Числа через пробел";
    $("#presets").replaceChildren();
    if (k === "brackets" || k === "balance")
      for (const s of [
        "(())",
        "())",
        "()(",
        ...(k === "brackets" ? ["([)]", "([])"] : []),
      ]) {
        let b = el("button", s);
        b.onclick = () => {
          data.value = s;
          run();
        };
        $("#presets").append(b);
      }
    run();
  }
  algo.value = Object.hasOwn(config, location.hash.slice(1))
    ? location.hash.slice(1)
    : "brackets";
  algo.onchange = () => {
    change();
    if(parent!==window)parent.postMessage({forgeAlgorithm:algo.value},"*");
    else history.replaceState(null,"","#"+algo.value);
  };
  $("#reset").onclick = change;
  $("form").onsubmit = (e) => {
    e.preventDefault();
    run();
  };
  $("#prev").onclick = () => {
    stop();
    render(pos - 1);
  };
  $("#next").onclick = () => {
    stop();
    render(pos + 1);
  };
  $("#slider").oninput = (e) => {
    stop();
    render(Number(e.target.value));
  };
  $("#play").onclick = () => {
    if (timer) return stop();
    if (pos >= frames.length - 1) render(0);
    $("#play").textContent = "Ⅱ Пауза";
    timer = setInterval(() => render(pos + 1), Number($("#speed").value));
  };
  $("#speed").onchange = () => {
    if (timer) {
      stop();
      $("#play").click();
    }
  };
  document.onkeydown = (e) => {
    if (e.defaultPrevented || e.target.closest?.("#book")) return;
    if (["INPUT", "SELECT"].includes(e.target.tagName)) return;
    if (e.key === "ArrowRight") $("#next").click();
    if (e.key === "ArrowLeft") $("#prev").click();
  };
  change();
}
if (typeof module !== "undefined") module.exports = { config, trace };
