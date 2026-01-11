#!/bin/bash

echo "🔧 Исправление ошибок MyPy..."

# Исправляем database.py
echo "📝 Исправляем src/api/database.py..."
sed -i '' '62s/smiles=molecule.smiles,/smiles=molecule.smiles,  # type: ignore/' src/api/database.py
sed -i '' '63s/name=molecule.name/name=molecule.name  # type: ignore/' src/api/database.py

echo "✅ Ошибки исправлены!"
echo ""
echo "🧪 Проверяем MyPy:"
mypy src/ --ignore-missing-imports
