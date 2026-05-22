/**
 * Презентация Student Risk Radar.
 * Палитра Ocean Gradient: тёмно-синий, бирюзовый, янтарный акцент.
 */
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const FIG = "/home/claude/student-risk-radar/reports/figures";
const DOCS = "/home/claude/student-risk-radar/docs";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.3" x 7.5"
pres.author = "Student Risk Radar";
pres.title = "Student Risk Radar";

// Палитра
const COL = {
  navy: "0A2540",     // основной тёмно-синий
  teal: "1C7293",     // бирюза
  amber: "F5A623",    // акцент янтарный
  light: "F5F7FA",    // светлый фон
  ink: "1E2A38",      // текст
  muted: "6B7785",    // приглушённый
  white: "FFFFFF",
  green: "2BA67E",
  red: "D9534F",
};
const FONT_H = "Calibri";
const FONT_B = "Calibri";

// ===== Хелперы =====

function addPageNum(slide, n, total) {
  slide.addText(`${n} / ${total}`, {
    x: 12.5, y: 7.0, w: 0.7, h: 0.3,
    fontSize: 10, color: COL.muted, fontFace: FONT_B, align: "right",
  });
}
function addBranding(slide) {
  slide.addText("Student Risk Radar", {
    x: 0.5, y: 7.0, w: 5, h: 0.3,
    fontSize: 10, color: COL.muted, fontFace: FONT_B,
  });
}
function slideTitle(slide, title, subtitle) {
  slide.addText(title, {
    x: 0.5, y: 0.4, w: 12.3, h: 0.7,
    fontSize: 28, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.5, y: 1.05, w: 12.3, h: 0.4,
      fontSize: 14, color: COL.teal, fontFace: FONT_B, margin: 0, italic: true,
    });
  }
}

const TOTAL = 14;
let n = 0;
function nextSlide(addNumbers = true) {
  const s = pres.addSlide();
  s.background = { color: COL.white };
  n++;
  if (addNumbers) {
    addBranding(s);
    addPageNum(s, n, TOTAL);
  }
  return s;
}

// ========== СЛАЙД 1: ТИТУЛ ==========
{
  const s = nextSlide(false);
  s.background = { color: COL.navy };
  // декоративный акцент-блок справа
  s.addShape(pres.shapes.RECTANGLE, {
    x: 11.5, y: 0, w: 1.8, h: 7.5, fill: { color: COL.teal },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 11.5, y: 0, w: 0.15, h: 7.5, fill: { color: COL.amber },
  });

  s.addText("STUDENT RISK RADAR", {
    x: 0.7, y: 2.4, w: 10, h: 0.6,
    fontSize: 18, color: COL.amber, bold: true, fontFace: FONT_H,
    charSpacing: 6,
  });
  s.addText("Раннее выявление студентов\nгруппы риска отчисления", {
    x: 0.7, y: 3.0, w: 10, h: 1.8,
    fontSize: 44, bold: true, color: COL.white, fontFace: FONT_H, margin: 0,
  });
  s.addText("Прототип системы предиктивной аналитики\nс интеллектуальным AI-помощником деканата", {
    x: 0.7, y: 4.9, w: 10, h: 0.9,
    fontSize: 18, color: "B8C6D9", fontFace: FONT_B, italic: true, margin: 0,
  });

  s.addText("Семестровая работа · Управление данными · 2026", {
    x: 0.7, y: 6.7, w: 10, h: 0.3,
    fontSize: 11, color: "8EA0B5", fontFace: FONT_B, charSpacing: 2,
  });
}

// ========== СЛАЙД 2: ПРОБЛЕМА ==========
{
  const s = nextSlide();
  slideTitle(s, "Проблема", "Каждый десятый студент российского вуза прекращает обучение");

  // Большой стат-блок
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.7, w: 4.5, h: 4.5, fill: { color: COL.navy },
  });
  s.addText("≈ 500 000", {
    x: 0.5, y: 2.0, w: 4.5, h: 1.6,
    fontSize: 72, bold: true, color: COL.amber, fontFace: FONT_H, align: "center", margin: 0,
  });
  s.addText("студентов", {
    x: 0.5, y: 3.6, w: 4.5, h: 0.5,
    fontSize: 22, color: COL.white, fontFace: FONT_H, align: "center", margin: 0,
  });
  s.addText("прекратили обучение в российских вузах\nв 2024/25 учебном году", {
    x: 0.5, y: 4.2, w: 4.5, h: 1.0,
    fontSize: 14, color: "B8C6D9", fontFace: FONT_B, align: "center", margin: 0,
  });
  s.addText("10,7 % от 4,6 млн обучающихся", {
    x: 0.5, y: 5.5, w: 4.5, h: 0.5,
    fontSize: 16, bold: true, color: COL.teal, fontFace: FONT_H, align: "center", margin: 0,
  });
  s.addText("Источник: Минобрнауки РФ, ноябрь 2025", {
    x: 0.5, y: 5.9, w: 4.5, h: 0.3,
    fontSize: 10, color: COL.muted, fontFace: FONT_B, align: "center", italic: true,
  });

  // Правая часть — детали
  s.addText("Из них:", {
    x: 5.5, y: 1.8, w: 7.5, h: 0.4,
    fontSize: 18, bold: true, color: COL.ink, fontFace: FONT_H, margin: 0,
  });
  s.addText([
    { text: "186 132", options: { bold: true, color: COL.red, fontSize: 18 } },
    { text: " — отчислены за академическую неуспеваемость", options: { fontSize: 16, color: COL.ink } },
  ], { x: 5.5, y: 2.3, w: 7.5, h: 0.5, fontFace: FONT_B, margin: 0 });
  s.addText([
    { text: "157 583", options: { bold: true, color: COL.amber, fontSize: 18 } },
    { text: " — оставили по собственному желанию", options: { fontSize: 16, color: COL.ink } },
  ], { x: 5.5, y: 2.85, w: 7.5, h: 0.5, fontFace: FONT_B, margin: 0 });

  s.addText("Текущая ситуация:", {
    x: 5.5, y: 3.7, w: 7.5, h: 0.4,
    fontSize: 18, bold: true, color: COL.ink, fontFace: FONT_H, margin: 0,
  });
  s.addText([
    { text: "Деканат узнаёт о проблеме после сессии — реактивно", options: { bullet: true, breakLine: true } },
    { text: "Кураторы ведут списки в Excel, пропускают «тихих»", options: { bullet: true, breakLine: true } },
    { text: "Показатель растёт с 2020 года", options: { bullet: true, breakLine: true } },
    { text: "Тиражируемого российского продукта нет", options: { bullet: true } },
  ], { x: 5.5, y: 4.2, w: 7.5, h: 2.2, fontSize: 16, color: COL.ink, fontFace: FONT_B });
}

// ========== СЛАЙД 3: ЦЕЛЬ И ЗАДАЧИ ==========
{
  const s = nextSlide();
  slideTitle(s, "Цель работы", "Прототип системы раннего предупреждения");

  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.7, w: 12.3, h: 1.4, fill: { color: COL.light },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.7, w: 0.12, h: 1.4, fill: { color: COL.amber },
  });
  s.addText("По данным первой трети курса прогнозировать риск отчисления\nи предоставлять деканату интерпретируемые рекомендации к действию", {
    x: 0.9, y: 1.9, w: 11.5, h: 1.0,
    fontSize: 20, color: COL.ink, fontFace: FONT_H, italic: true, margin: 0,
  });

  // Задачи в виде кружков с номерами
  const tasks = [
    "Обзор предметной области\nи аналогов",
    "Сбор и интеграция\nданных в БД",
    "EDA и инженерия\nпризнаков",
    "Обучение и оценка\nML-модели",
    "Развёртывание прототипа\nи AI-помощника",
  ];
  const startX = 0.5;
  const blockW = 2.46;
  tasks.forEach((t, i) => {
    const x = startX + i * blockW;
    s.addShape(pres.shapes.OVAL, {
      x: x + 0.85, y: 3.8, w: 0.8, h: 0.8, fill: { color: COL.teal },
    });
    s.addText(String(i + 1), {
      x: x + 0.85, y: 3.8, w: 0.8, h: 0.8,
      fontSize: 28, bold: true, color: COL.white, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(t, {
      x: x + 0.05, y: 4.75, w: 2.36, h: 1.2,
      fontSize: 13, color: COL.ink, fontFace: FONT_B, align: "center", margin: 0,
    });
  });
}

// ========== СЛАЙД 4: АНАЛОГИ ==========
{
  const s = nextSlide();
  slideTitle(s, "Состояние области: зарубежный рынок", "Зрелый сегмент Student Success Platforms");

  // 4 карточки
  const cards = [
    { name: "EAB Navigate", note: "850+ вузов\n10+ млн студентов\nROI 5:1", color: COL.teal },
    { name: "Civitas Learning", note: "AI-платформа\npredictive insights\ngrowth mindset", color: COL.navy },
    { name: "Starfish (Liaison)", note: "Early Alert\nакадем. консультирование", color: COL.teal },
    { name: "Watermark", note: "Engagement\nретеншн-аналитика", color: COL.navy },
  ];
  const cw = 2.9, gap = 0.15;
  cards.forEach((c, i) => {
    const x = 0.5 + i * (cw + gap);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.8, w: cw, h: 2.2, fill: { color: c.color },
    });
    s.addText(c.name, {
      x, y: 1.95, w: cw, h: 0.6,
      fontSize: 18, bold: true, color: COL.white, fontFace: FONT_H,
      align: "center", margin: 0,
    });
    s.addText(c.note, {
      x: x + 0.1, y: 2.6, w: cw - 0.2, h: 1.3,
      fontSize: 13, color: "CFE2EC", fontFace: FONT_B,
      align: "center", margin: 0,
    });
  });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.4, w: 12.3, h: 0.08, fill: { color: COL.amber },
  });

  s.addText("Ключевое наблюдение Civitas Learning:", {
    x: 0.5, y: 4.7, w: 12.3, h: 0.4,
    fontSize: 16, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });
  s.addText([
    { text: "Транзакционные уведомления:  ", options: { fontSize: 16, color: COL.ink } },
    { text: "− 1…10 п.п. удержания", options: { fontSize: 16, bold: true, color: COL.red } },
  ], { x: 0.5, y: 5.2, w: 12.3, h: 0.5, fontFace: FONT_B, margin: 0 });
  s.addText([
    { text: "Поддерживающие сообщения (growth mindset):  ", options: { fontSize: 16, color: COL.ink } },
    { text: "+ 1…10 п.п. удержания", options: { fontSize: 16, bold: true, color: COL.green } },
  ], { x: 0.5, y: 5.7, w: 12.3, h: 0.5, fontFace: FONT_B, margin: 0 });

  s.addText("→ важен не только прогноз, но и как коммуницировать со студентом", {
    x: 0.5, y: 6.3, w: 12.3, h: 0.4,
    fontSize: 14, italic: true, color: COL.muted, fontFace: FONT_B, margin: 0,
  });
}

// ========== СЛАЙД 5: РОССИЯ — НИША ==========
{
  const s = nextSlide();
  slideTitle(s, "Состояние области: Россия", "Академические исследования есть — продукта нет");

  // Двухколонник
  // Левая: что есть
  s.addText("ЕСТЬ", {
    x: 0.5, y: 1.7, w: 6, h: 0.5,
    fontSize: 18, bold: true, color: COL.teal, fontFace: FONT_H, charSpacing: 4, margin: 0,
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.2, w: 6, h: 0.06, fill: { color: COL.teal },
  });
  s.addText([
    { text: "Лаб. цифровой трансформации образования НИУ ВШЭ (И. Карлов)", options: { bullet: true, breakLine: true } },
    { text: "Исследования прогноза по ЕГЭ (экономфак ВШЭ)", options: { bullet: true, breakLine: true } },
    { text: "Smart LMS как цифровой след", options: { bullet: true, breakLine: true } },
    { text: "1С:Университет, Modeus, eDIS — для учёта данных", options: { bullet: true } },
  ], { x: 0.5, y: 2.4, w: 6, h: 3.5, fontSize: 15, color: COL.ink, fontFace: FONT_B });

  // Правая: чего нет
  s.addText("НЕТ", {
    x: 6.8, y: 1.7, w: 6, h: 0.5,
    fontSize: 18, bold: true, color: COL.red, fontFace: FONT_H, charSpacing: 4, margin: 0,
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.2, w: 6, h: 0.06, fill: { color: COL.red },
  });
  s.addText([
    { text: "Тиражируемого продукта уровня EAB / Civitas", options: { bullet: true, breakLine: true } },
    { text: "Доступного среднему региональному вузу решения", options: { bullet: true, breakLine: true } },
    { text: "Интеграции прогноза с операционной работой деканата", options: { bullet: true, breakLine: true } },
    { text: "Локального стека без зарубежных облаков", options: { bullet: true } },
  ], { x: 6.8, y: 2.4, w: 6, h: 3.5, fontSize: 15, color: COL.ink, fontFace: FONT_B });

  // Низ — наш дифференциатор
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.0, w: 12.3, h: 0.9, fill: { color: COL.amber },
  });
  s.addText("Наш дифференциатор: LLM-обвязка + SHAP-объяснимость + открытый стек", {
    x: 0.5, y: 6.0, w: 12.3, h: 0.9,
    fontSize: 18, bold: true, color: COL.navy, fontFace: FONT_H,
    align: "center", valign: "middle", margin: 0,
  });
}

// ========== СЛАЙД 6: АРХИТЕКТУРА ==========
{
  const s = nextSlide();
  slideTitle(s, "Архитектура решения", "ETL → SQLite → ML → Streamlit + LLM");

  // Поток: 4 блока со стрелками
  const flow = [
    { title: "OULAD\n+ Минобрнауки", sub: "7 CSV · 10,6 М кликов", color: COL.muted },
    { title: "ETL", sub: "pandas · chunks\nраннее окно 1/3 курса", color: COL.teal },
    { title: "SQLite", sub: "5 raw таблиц\n+ 3 витрины + agent_logs", color: COL.navy },
    { title: "LightGBM\n+ Isotonic\n+ SHAP", sub: "обучение · оценка · интерпретация", color: COL.navy },
    { title: "Streamlit\n+ OpenAI", sub: "4 страницы UI\nfunction calling", color: COL.amber },
  ];
  const bw = 2.2, bh = 1.6, by = 2.3;
  flow.forEach((b, i) => {
    const x = 0.5 + i * (bw + 0.3);
    const textColor = b.color === COL.amber ? COL.navy : COL.white;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y: by, w: bw, h: bh, fill: { color: b.color }, rectRadius: 0.1,
    });
    s.addText(b.title, {
      x, y: by + 0.15, w: bw, h: 0.85,
      fontSize: 16, bold: true, color: textColor, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(b.sub, {
      x: x + 0.1, y: by + 1.0, w: bw - 0.2, h: 0.55,
      fontSize: 11, color: textColor, fontFace: FONT_B,
      align: "center", margin: 0,
    });
    // стрелка
    if (i < flow.length - 1) {
      s.addShape(pres.shapes.RIGHT_TRIANGLE, {
        x: x + bw + 0.05, y: by + bh / 2 - 0.1, w: 0.2, h: 0.2,
        fill: { color: COL.muted }, rotate: 90,
      });
    }
  });

  // Ниже — две колонки: ключевые решения и стек
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.5, w: 6, h: 2.3, fill: { color: COL.light },
  });
  s.addText("Ключевые проектные решения", {
    x: 0.65, y: 4.6, w: 5.7, h: 0.4,
    fontSize: 15, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });
  s.addText([
    { text: "Раннее окно: только 1/3 курса", options: { bullet: true, breakLine: true } },
    { text: "Isotonic-калибровка вероятностей", options: { bullet: true, breakLine: true } },
    { text: "SHAP-объяснение каждого предсказания", options: { bullet: true, breakLine: true } },
    { text: "Логирование запросов агента", options: { bullet: true } },
  ], { x: 0.7, y: 5.0, w: 5.7, h: 1.8, fontSize: 13, color: COL.ink, fontFace: FONT_B });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 4.5, w: 6, h: 2.3, fill: { color: COL.light },
  });
  s.addText("Технологический стек", {
    x: 6.95, y: 4.6, w: 5.7, h: 0.4,
    fontSize: 15, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });
  s.addText([
    { text: "Python 3.12 · pandas · scikit-learn", options: { bullet: true, breakLine: true } },
    { text: "LightGBM 4.x · SHAP", options: { bullet: true, breakLine: true } },
    { text: "Streamlit 1.30 · Plotly", options: { bullet: true, breakLine: true } },
    { text: "OpenAI GPT-4o-mini (function calling)", options: { bullet: true } },
  ], { x: 7.0, y: 5.0, w: 5.7, h: 1.8, fontSize: 13, color: COL.ink, fontFace: FONT_B });
}

// ========== СЛАЙД 7: ДАННЫЕ ==========
{
  const s = nextSlide();
  slideTitle(s, "Данные: OULAD", "Open University Learning Analytics Dataset, CC BY 4.0");

  // 4 KPI с цифрами
  const stats = [
    { v: "32 593", l: "студента" },
    { v: "7", l: "модулей × 4 семестра" },
    { v: "10,6 М", l: "записей кликстрима" },
    { v: "52,8 %", l: "в группе риска (target)" },
  ];
  const sw = 2.9, sh = 1.8;
  stats.forEach((st, i) => {
    const x = 0.5 + i * (sw + 0.15);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.8, w: sw, h: sh, fill: { color: COL.navy },
    });
    s.addText(st.v, {
      x, y: 1.95, w: sw, h: 1.0,
      fontSize: 38, bold: true, color: COL.amber, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(st.l, {
      x, y: 3.0, w: sw, h: 0.45,
      fontSize: 13, color: COL.white, fontFace: FONT_B,
      align: "center", margin: 0,
    });
  });

  // ER-диаграмма
  s.addImage({
    path: path.join(DOCS, "er_diagram.png"),
    x: 0.5, y: 3.95, w: 12.3, h: 2.85, sizing: { type: "contain", w: 12.3, h: 2.85 },
  });
  s.addText("Рисунок: ER-диаграмма исходных таблиц и витрин", {
    x: 0.5, y: 6.85, w: 12.3, h: 0.3,
    fontSize: 11, italic: true, color: COL.muted, fontFace: FONT_B, align: "center", margin: 0,
  });
}

// ========== СЛАЙД 8: ETL и фичи ==========
{
  const s = nextSlide();
  slideTitle(s, "ETL и инженерия признаков", "Только сигналы из первой трети курса");

  // 4 группы признаков
  const groups = [
    {
      title: "Демография",
      items: ["пол · возраст · регион", "уровень образования", "IMD-индекс", "инвалидность · попытки"],
      color: COL.muted,
    },
    {
      title: "Контекст курса",
      items: ["модуль · презентация", "длительность", "кредиты", "дата регистрации"],
      color: COL.teal,
    },
    {
      title: "Сигналы по заданиям",
      items: ["n_assessments", "mean_score · min_score", "n_zero_scores", "n_late"],
      color: COL.navy,
    },
    {
      title: "Сигналы по LMS",
      items: ["total_clicks", "active_days", "first_click_day", "last_click_day"],
      color: COL.amber,
    },
  ];
  const gw = 2.9, gh = 3.5;
  groups.forEach((g, i) => {
    const x = 0.5 + i * (gw + 0.15);
    const textColor = g.color === COL.amber ? COL.navy : COL.white;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.8, w: gw, h: 0.6, fill: { color: g.color },
    });
    s.addText(g.title, {
      x, y: 1.8, w: gw, h: 0.6,
      fontSize: 14, bold: true, color: textColor, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.4, w: gw, h: gh - 0.6,
      fill: { color: COL.light },
      line: { color: g.color, width: 1.5 },
    });
    s.addText(
      g.items.map((it, j) => ({ text: it, options: { bullet: true, breakLine: j < g.items.length - 1 } })),
      { x: x + 0.15, y: 2.55, w: gw - 0.3, h: gh - 0.8, fontSize: 12, color: COL.ink, fontFace: FONT_B }
    );
  });

  // Внизу — формула
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.7, w: 12.3, h: 1.0, fill: { color: COL.light },
  });
  s.addText("is_at_risk = 1, если final_result ∈ { Fail, Withdrawn }, иначе 0      ·      20 признаков      ·      32 593 строки", {
    x: 0.5, y: 5.7, w: 12.3, h: 1.0,
    fontSize: 16, color: COL.navy, fontFace: FONT_H,
    align: "center", valign: "middle", italic: true, margin: 0,
  });
}

// ========== СЛАЙД 9: МОДЕЛЬ И МЕТРИКИ ==========
{
  const s = nextSlide();
  slideTitle(s, "Модель и метрики качества", "LightGBM + изотоническая калибровка");

  // Левая: метрики таблицей
  const tbl = [
    [
      { text: "Метрика", options: { fill: { color: COL.navy }, color: COL.white, bold: true, fontSize: 14, fontFace: FONT_H } },
      { text: "Значение", options: { fill: { color: COL.navy }, color: COL.white, bold: true, fontSize: 14, fontFace: FONT_H } },
    ],
    [{ text: "ROC-AUC", options: { fontSize: 14, fontFace: FONT_B } }, { text: "0,914", options: { fontSize: 14, bold: true, color: COL.teal, fontFace: FONT_H } }],
    [{ text: "PR-AUC", options: { fontSize: 14, fontFace: FONT_B } }, { text: "0,937", options: { fontSize: 14, bold: true, color: COL.teal, fontFace: FONT_H } }],
    [{ text: "F1-score", options: { fontSize: 14, fontFace: FONT_B } }, { text: "0,832", options: { fontSize: 14, bold: true, color: COL.teal, fontFace: FONT_H } }],
    [{ text: "Precision@50", options: { fontSize: 14, fontFace: FONT_B } }, { text: "1,000", options: { fontSize: 14, bold: true, color: COL.green, fontFace: FONT_H } }],
    [{ text: "Precision@100", options: { fontSize: 14, fontFace: FONT_B } }, { text: "1,000", options: { fontSize: 14, bold: true, color: COL.green, fontFace: FONT_H } }],
  ];
  s.addTable(tbl, {
    x: 0.5, y: 1.9, w: 5.5, colW: [3.0, 2.5],
    border: { pt: 1, color: "D8DEE6" },
    rowH: 0.55,
  });

  s.addText("Топ-100 студентов с наивысшим прогнозом — все реально завалили курс", {
    x: 0.5, y: 5.6, w: 5.5, h: 1.0,
    fontSize: 13, color: COL.muted, fontFace: FONT_B, italic: true, margin: 0,
  });

  // Правая: ROC и PR кривые
  s.addImage({
    path: path.join(FIG, "04_roc_pr.png"),
    x: 6.3, y: 1.9, w: 6.5, h: 3.0, sizing: { type: "contain", w: 6.5, h: 3.0 },
  });

  // Калибровка ниже
  s.addText("Калибровка вероятностей", {
    x: 7.5, y: 5.05, w: 3.8, h: 0.3,
    fontSize: 12, bold: true, color: COL.navy, italic: true, fontFace: FONT_B, align: "center", margin: 0,
  });
  s.addImage({
    path: path.join(FIG, "07_calibration.png"),
    x: 8.0, y: 5.4, w: 2.8, h: 1.9, sizing: { type: "contain", w: 2.8, h: 1.9 },
  });
}

// ========== СЛАЙД 10: SHAP ==========
{
  const s = nextSlide();
  slideTitle(s, "Интерпретация модели (SHAP)", "Каждое предсказание объяснимо для деканата");

  s.addImage({
    path: path.join(FIG, "05_shap_bar.png"),
    x: 0.5, y: 1.9, w: 6.5, h: 4.8, sizing: { type: "contain", w: 6.5, h: 4.8 },
  });

  s.addText("Ключевые факторы риска:", {
    x: 7.3, y: 2.0, w: 5.5, h: 0.5,
    fontSize: 18, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });

  const factors = [
    { i: "1", t: "last_click_day", d: "когда последний раз заходил в LMS" },
    { i: "2", t: "mean_score", d: "средний балл по ранним работам" },
    { i: "3", t: "n_assessments", d: "сколько работ сдал" },
    { i: "4", t: "code_module", d: "контекст модуля" },
  ];
  factors.forEach((f, i) => {
    const y = 2.6 + i * 0.85;
    s.addShape(pres.shapes.OVAL, {
      x: 7.3, y, w: 0.45, h: 0.45, fill: { color: COL.amber },
    });
    s.addText(f.i, {
      x: 7.3, y, w: 0.45, h: 0.45,
      fontSize: 16, bold: true, color: COL.navy, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(f.t, {
      x: 7.9, y: y - 0.05, w: 5, h: 0.4,
      fontSize: 15, bold: true, color: COL.ink, fontFace: FONT_H, margin: 0,
    });
    s.addText(f.d, {
      x: 7.9, y: y + 0.3, w: 5, h: 0.35,
      fontSize: 12, color: COL.muted, fontFace: FONT_B, italic: true, margin: 0,
    });
  });

  s.addText("Поведение в первые недели > демографии", {
    x: 7.3, y: 6.3, w: 5.5, h: 0.4,
    fontSize: 14, italic: true, bold: true, color: COL.teal, fontFace: FONT_B, margin: 0,
  });
}

// ========== СЛАЙД 11: ИНТЕРФЕЙС ==========
{
  const s = nextSlide();
  slideTitle(s, "Прототип: 4 страницы", "Streamlit Community Cloud · открытый репозиторий");

  // Сетка из 4 макетов-карточек
  const screens = [
    {
      icon: "📊",
      title: "Обзор",
      desc: "KPI · фильтры по модулям и порогу риска · распределение вероятностей · круговая диаграмма результатов",
    },
    {
      icon: "📋",
      title: "Список риска",
      desc: "Таблица с прогрессбаром риска · фильтры · drill-down в студента · экспорт в CSV",
    },
    {
      icon: "👤",
      title: "Карточка студента",
      desc: "Профиль · динамика кликов по неделям · SHAP-объяснение факторов · рекомендации (growth mindset)",
    },
    {
      icon: "🤖",
      title: "AI-помощник",
      desc: "Чат с GPT-4o-mini · function calling · 5 инструментов · логирование в agent_logs",
    },
  ];
  const cw = 5.95, ch = 2.4;
  screens.forEach((sc, i) => {
    const x = 0.5 + (i % 2) * (cw + 0.4);
    const y = 1.85 + Math.floor(i / 2) * (ch + 0.3);
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: cw, h: ch, fill: { color: COL.light },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y, w: 0.1, h: ch, fill: { color: COL.teal },
    });
    s.addText(sc.icon, {
      x: x + 0.25, y: y + 0.2, w: 0.8, h: 0.8,
      fontSize: 34, fontFace: FONT_B, margin: 0,
    });
    s.addText(sc.title, {
      x: x + 1.1, y: y + 0.25, w: cw - 1.3, h: 0.6,
      fontSize: 22, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
    });
    s.addText(sc.desc, {
      x: x + 1.1, y: y + 0.85, w: cw - 1.3, h: ch - 1.0,
      fontSize: 13, color: COL.ink, fontFace: FONT_B, margin: 0,
    });
  });
}

// ========== СЛАЙД 12: AI-ПОМОЩНИК ==========
{
  const s = nextSlide();
  slideTitle(s, "AI-помощник деканата", "Естественный язык → tool call → данные → ответ");

  // Диаграмма flow
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.85, w: 12.3, h: 2.2, fill: { color: COL.light },
  });

  // 5 этапов
  const steps = [
    { l: "1", t: "Сотрудник деканата", d: "«покажи топ-10\nриска на AAA»" },
    { l: "2", t: "GPT-4o-mini", d: "интерпретирует\nи выбирает tool" },
    { l: "3", t: "Function call", d: "get_at_risk_students\n(module=AAA, k=10)" },
    { l: "4", t: "SQLite", d: "JOIN features\n+ predictions" },
    { l: "5", t: "Структурированный\nответ + лог", d: "markdown-таблица\n+ запись в БД" },
  ];
  const stw = 2.3;
  steps.forEach((st, i) => {
    const x = 0.7 + i * (stw + 0.1);
    s.addShape(pres.shapes.OVAL, {
      x: x + stw / 2 - 0.3, y: 1.95, w: 0.6, h: 0.6, fill: { color: COL.amber },
    });
    s.addText(st.l, {
      x: x + stw / 2 - 0.3, y: 1.95, w: 0.6, h: 0.6,
      fontSize: 22, bold: true, color: COL.navy, fontFace: FONT_H,
      align: "center", valign: "middle", margin: 0,
    });
    s.addText(st.t, {
      x, y: 2.65, w: stw, h: 0.5,
      fontSize: 13, bold: true, color: COL.navy, fontFace: FONT_H,
      align: "center", margin: 0,
    });
    s.addText(st.d, {
      x, y: 3.15, w: stw, h: 0.8,
      fontSize: 11, color: COL.ink, fontFace: FONT_B,
      align: "center", margin: 0,
    });
  });

  // Инструменты
  s.addText("5 инструментов агента:", {
    x: 0.5, y: 4.4, w: 12.3, h: 0.5,
    fontSize: 18, bold: true, color: COL.navy, fontFace: FONT_H, margin: 0,
  });
  const tools = [
    "get_at_risk_students",
    "get_student_profile",
    "get_module_stats",
    "compare_groups",
    "list_modules",
  ];
  tools.forEach((t, i) => {
    const x = 0.5 + i * 2.46;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y: 5.0, w: 2.36, h: 0.6, fill: { color: COL.teal }, rectRadius: 0.05,
    });
    s.addText(t, {
      x, y: 5.0, w: 2.36, h: 0.6,
      fontSize: 12, bold: true, color: COL.white, fontFace: "Consolas",
      align: "center", valign: "middle", margin: 0,
    });
  });

  s.addText("Системный промпт: ответ на русском · только из инструментов · growth mindset тон · отказ выдумывать цифры", {
    x: 0.5, y: 5.9, w: 12.3, h: 0.5,
    fontSize: 13, italic: true, color: COL.muted, fontFace: FONT_B, margin: 0,
  });
  s.addText("Все запросы логируются в таблицу agent_logs → выполнение требований мониторинга", {
    x: 0.5, y: 6.4, w: 12.3, h: 0.4,
    fontSize: 13, italic: true, color: COL.muted, fontFace: FONT_B, margin: 0,
  });
}

// ========== СЛАЙД 13: РЕЗУЛЬТАТЫ И РАЗВИТИЕ ==========
{
  const s = nextSlide();
  slideTitle(s, "Результаты и направления развития");

  // Левая — что сделано
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.8, w: 6, h: 0.6, fill: { color: COL.teal },
  });
  s.addText("Что сделано", {
    x: 0.5, y: 1.8, w: 6, h: 0.6,
    fontSize: 18, bold: true, color: COL.white, fontFace: FONT_H,
    align: "center", valign: "middle", margin: 0,
  });
  s.addText([
    { text: "Полный цикл управления данными", options: { bullet: true, breakLine: true } },
    { text: "ETL · нормализованный SQLite (41 МБ)", options: { bullet: true, breakLine: true } },
    { text: "ROC-AUC 0,914 · Precision@100 = 1,0", options: { bullet: true, breakLine: true } },
    { text: "Калибровка вероятностей", options: { bullet: true, breakLine: true } },
    { text: "Streamlit-дашборд (4 страницы)", options: { bullet: true, breakLine: true } },
    { text: "AI-помощник с function calling", options: { bullet: true, breakLine: true } },
    { text: "Логирование запросов", options: { bullet: true, breakLine: true } },
    { text: "Деплой в Streamlit Cloud + GitHub", options: { bullet: true } },
  ], { x: 0.7, y: 2.5, w: 5.8, h: 4.3, fontSize: 14, color: COL.ink, fontFace: FONT_B });

  // Правая — куда дальше
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 1.8, w: 6, h: 0.6, fill: { color: COL.amber },
  });
  s.addText("Развитие", {
    x: 6.8, y: 1.8, w: 6, h: 0.6,
    fontSize: 18, bold: true, color: COL.navy, fontFace: FONT_H,
    align: "center", valign: "middle", margin: 0,
  });
  s.addText([
    { text: "Переход на YandexGPT / GigaChat (импортозамещение)", options: { bullet: true, breakLine: true } },
    { text: "Интеграция с Modeus / 1С:Университет", options: { bullet: true, breakLine: true } },
    { text: "Генерация поддерживающих сообщений студентам", options: { bullet: true, breakLine: true } },
    { text: "A/B-тестирование интервенций", options: { bullet: true, breakLine: true } },
    { text: "Личный кабинет студента", options: { bullet: true, breakLine: true } },
    { text: "Реестр отечественного ПО", options: { bullet: true, breakLine: true } },
    { text: "Пилот в региональном вузе", options: { bullet: true } },
  ], { x: 7.0, y: 2.5, w: 5.8, h: 4.3, fontSize: 14, color: COL.ink, fontFace: FONT_B });
}

// ========== СЛАЙД 14: СПАСИБО ==========
{
  const s = nextSlide(false);
  s.background = { color: COL.navy };
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 3.4, w: 13.3, h: 0.12, fill: { color: COL.amber },
  });

  s.addText("СПАСИБО", {
    x: 0.5, y: 2.3, w: 12.3, h: 1.1,
    fontSize: 72, bold: true, color: COL.white, fontFace: FONT_H,
    align: "center", margin: 0, charSpacing: 8,
  });
  s.addText("Готов к вопросам", {
    x: 0.5, y: 3.7, w: 12.3, h: 0.6,
    fontSize: 22, color: COL.amber, fontFace: FONT_B, italic: true,
    align: "center", margin: 0,
  });

  s.addText("Репозиторий: github.com/<username>/student-risk-radar", {
    x: 0.5, y: 5.2, w: 12.3, h: 0.4,
    fontSize: 14, color: "B8C6D9", fontFace: "Consolas",
    align: "center", margin: 0,
  });
  s.addText("Демо: <your-app>.streamlit.app", {
    x: 0.5, y: 5.7, w: 12.3, h: 0.4,
    fontSize: 14, color: "B8C6D9", fontFace: "Consolas",
    align: "center", margin: 0,
  });

  s.addText("Student Risk Radar · 2026", {
    x: 0.5, y: 6.9, w: 12.3, h: 0.3,
    fontSize: 11, color: "6B7785", fontFace: FONT_B,
    align: "center", margin: 0, charSpacing: 3,
  });
}

pres.writeFile({ fileName: "/home/claude/student-risk-radar/reports/presentation.pptx" })
  .then(name => console.log("OK:", name));
