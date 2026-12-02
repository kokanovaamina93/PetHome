#!/bin/bash
# PetHome AI Quality Manager — запуск на MacBook одним двойным щелчком.
cd "$(dirname "$0")" || exit 1
ROOT="$(pwd)"
echo "== PetHome AI Quality Manager =="

# 1. Python-окружение
if [ ! -x ".venv/bin/python" ]; then
  echo "Создаю виртуальное окружение Python…"
  python3 -m venv .venv || { echo "Нужен Python 3.11+ (brew install python)"; read -r; exit 1; }
fi
.venv/bin/pip install -q -r backend/requirements.txt
.venv/bin/pip install -q sqlalchemy PyJWT "pwdlib[argon2]" email-validator python-multipart Pillow PyMuPDF >/dev/null 2>&1

# 2. Frontend (сборка один раз; при изменении исходников — заново)
if ! command -v npm >/dev/null; then echo "Нужен Node.js (brew install node)"; read -r; exit 1; fi
if [ ! -d frontend/node_modules ]; then (cd frontend && npm install --no-audit --no-fund); fi
if [ ! -f frontend/dist/index.html ] || [ -n "$(find frontend/src -newer frontend/dist/index.html -print -quit)" ]; then
  (cd frontend && npm run build) || { echo "Ошибка сборки frontend"; read -r; exit 1; }
fi

# 3. Ollama
if ! command -v ollama >/dev/null; then
  echo "Ollama не найдена. Установите: brew install ollama (или https://ollama.com). Отчёты без неё не генерируются."
else
  if ! curl -sf http://localhost:11434/api/version >/dev/null; then
    echo "Запускаю Ollama…"; (ollama serve > "$ROOT/data/ollama.log" 2>&1 &); sleep 3
  fi
  ollama list | grep -q "qwen2.5:3b" || ollama pull qwen2.5:3b
fi

# 4. Данные GitHub (если кэша ещё нет)
if [ ! -f data/cache/github/issues.json ]; then
  echo "Первый сбор данных из GitHub…"
  .venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app.collector import github as g; g.collect_all()"
fi

# 5. Backend + интерфейс на http://127.0.0.1:8010
lsof -ti tcp:8010 | xargs kill 2>/dev/null
.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8010 &
PID=$!
for i in $(seq 1 30); do curl -sf http://127.0.0.1:8010/api/health >/dev/null && break; sleep 1; done
if curl -sf http://127.0.0.1:8010/api/health; then
  echo; echo "Готово: http://127.0.0.1:8010  (закройте окно или Ctrl+C для остановки)"
  open "http://127.0.0.1:8010"
else
  echo "API не отвечает — см. сообщения выше"
fi
wait $PID
