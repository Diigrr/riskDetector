"""Чат с LLM-агентом для деканата."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

# Подгружаем .env если он есть (для локального запуска)
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=True)
except ImportError:
    pass

from src.agent.tools import TOOL_REGISTRY, TOOL_SCHEMAS  # noqa: E402

DB = ROOT / "data" / "student_risk.sqlite"

st.set_page_config(page_title="AI-помощник", page_icon="🤖", layout="wide")

SYSTEM_PROMPT = """Ты — AI-помощник деканата вуза. Твоя задача — помогать сотрудникам анализировать данные об активности студентов и выявлять группы риска отчисления.

Правила:
1. Отвечай по-русски, кратко и по делу.
2. Используй доступные инструменты, чтобы получить актуальные данные. Никогда не выдумывай цифры.
3. Если деканат спрашивает «кто в риске», «покажи список», «какие группы рискуют» — обязательно вызови соответствующий инструмент.
4. Когда сообщаешь о студенте, всегда называй конкретные факторы из данных (баллы, активность, посещаемость), а не общие фразы.
5. Тон — поддерживающий и конструктивный. Если деканат планирует контакт со студентом, напоминай о принципе growth mindset: транзакционные уведомления снижают удержание, поддерживающие — повышают.
6. Если вопрос не про студентов и образовательные данные — вежливо переключи на тему.
7. Когда показываешь много данных, форматируй как таблицу markdown.
"""


def log_chat(role: str, content: str, tool_calls: str | None = None) -> None:
    """Логирует сообщение в SQLite — требование задания по разделу мониторинга."""
    conn = sqlite3.connect(DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_logs (
            ts TEXT,
            role TEXT,
            content TEXT,
            tool_calls TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO agent_logs (ts, role, content, tool_calls) VALUES (?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), role, content, tool_calls),
    )
    conn.commit()
    conn.close()


def get_api_key() -> str | None:
    """Достаёт ключ: сначала из .env, потом из Streamlit secrets, потом None."""
    # 1) переменная окружения (загружена из .env)
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key
    # 2) Streamlit secrets — только если файл существует
    try:
        return st.secrets["OPENAI_API_KEY"]
    except (FileNotFoundError, KeyError, st.errors.StreamlitSecretNotFoundError):
        return None
    except Exception:
        return None


def get_openai_client():
    key = get_api_key()
    if not key:
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=key)
    except Exception as e:
        st.error(f"Не удалось инициализировать OpenAI: {e}")
        return None


def run_agent(client, messages: list) -> tuple[str, list]:
    """Один проход агента с возможными tool calls."""
    final_messages = messages.copy()
    for _ in range(5):
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=final_messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.3,
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            final_messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )
            for tc in msg.tool_calls:
                fn = TOOL_REGISTRY.get(tc.function.name)
                try:
                    args = json.loads(tc.function.arguments)
                    result = fn(**args) if fn else {"error": "unknown tool"}
                except Exception as e:
                    result = {"error": str(e)}
                final_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                )
            continue
        return msg.content or "", final_messages

    return "(агент превысил лимит итераций)", final_messages


# ── UI

st.title("🤖 AI-помощник деканата")
st.caption(
    "Спрашивай на естественном языке — агент сам обращается к базе данных через инструменты. "
    "Это удобнее, чем разбираться с фильтрами на дашборде."
)

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

# Подсказки
with st.expander("💡 Примеры запросов", expanded=False):
    st.markdown(
        """
        - Покажи 10 студентов с наибольшим риском на модуле AAA
        - Сравни риск между мужчинами и женщинами на курсе BBB
        - Какие модули в среднем самые сложные?
        - Расскажи про студента 11391
        - Какие регионы дают наибольшую долю риска?
        - Среди студентов с инвалидностью — какой средний риск?
        """
    )

with st.expander("ℹ️ Как это работает", expanded=False):
    st.markdown(
        """
        Под капотом:
        1. Твой вопрос отправляется в **OpenAI GPT-4o-mini**.
        2. Модель решает, какой **инструмент** ей нужен (например — «получить топ риска по модулю AAA»).
        3. Инструмент идёт в нашу SQLite-базу и достаёт **реальные данные**.
        4. Модель формулирует ответ на основе этих данных — не выдумывая цифры.
        5. Всё сохраняется в журнал `agent_logs` для аудита.

        Доступные инструменты: получение списка риска, профиль студента,
        статистика по модулям, сравнение групп, список модулей.
        """
    )

client = get_openai_client()
if not client:
    st.warning(
        "⚠️ **Не указан OPENAI_API_KEY.** Чат работает в демо-режиме без LLM. "
        "Чтобы включить агента:\n\n"
        "• **Локально**: создайте файл `.env` в корне проекта (скопируйте из `.env.example`) "
        "и впишите туда ваш ключ OpenAI.\n\n"
        "• **На Streamlit Cloud**: в настройках приложения → Secrets добавьте:\n\n"
        "```toml\nOPENAI_API_KEY = \"sk-...\"\n```"
    )
    with st.expander("🔧 Демо: вызвать инструмент напрямую", expanded=True):
        st.caption("Без LLM можно протестировать сами инструменты — это те же функции, "
                   "которые вызывает агент.")
        tool = st.selectbox("Инструмент", list(TOOL_REGISTRY.keys()))
        args_str = st.text_area(
            "JSON-аргументы",
            value='{"threshold": 0.7, "limit": 5}' if tool == "get_at_risk_students" else "{}",
            height=80,
        )
        if st.button("Выполнить"):
            try:
                args = json.loads(args_str) if args_str.strip() else {}
                result = TOOL_REGISTRY[tool](**args)
                st.json(result)
            except Exception as e:
                st.error(str(e))

# показываем историю
for m in st.session_state.messages:
    if m["role"] in ("system", "tool") or "tool_calls" in m:
        continue
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("Спросите что-нибудь о студентах или модулях...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    log_chat("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    if client:
        with st.chat_message("assistant"):
            with st.spinner("Думаю..."):
                answer, new_msgs = run_agent(client, st.session_state.messages)
            tc_log = []
            for m in new_msgs[len(st.session_state.messages):]:
                if m.get("role") == "tool":
                    tc_log.append({"tool_call_id": m["tool_call_id"], "result_len": len(m["content"])})
            log_chat("assistant", answer, json.dumps(tc_log) if tc_log else None)
            st.markdown(answer)
            st.session_state.messages = new_msgs + [{"role": "assistant", "content": answer}]
    else:
        st.session_state.messages.append(
            {"role": "assistant", "content": "_(LLM отключён — задайте OPENAI_API_KEY)_"}
        )

if st.button("🗑️ Очистить чат"):
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    st.rerun()

st.divider()
st.caption(
    "📝 Все запросы логируются в таблицу `agent_logs` в SQLite — "
    "это требование задания по разделу мониторинга развёрнутой системы."
)
