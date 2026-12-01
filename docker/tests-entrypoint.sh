#!/bin/sh
set -eu

if [ "$#" -gt 0 ]; then
  exec "$@"
fi

python -m black --config src/backend/.black --check src/backend/app tests/backend
python -m flake8 --config src/backend/.flake8 src/backend/app
python -m pytest -c src/backend/pytest.ini tests/backend/unit tests/backend/integration

cd /workspace/src/frontend
npm run lint
npm run test:run
npm run build
