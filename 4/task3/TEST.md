# Тестирование кода Хэмминга (7,4)

## Тестовые файлы

- `test_input.txt` - тест с русским и английским текстом
- `test_simple.txt` - простой тест

## Примеры использования

### Кодирование (добавление избыточности)
```bash
python hamming.py encode test_input.txt encoded.bin
```

### Декодирование (с проверкой и исправлением ошибок)
```bash
python hamming.py decode encoded.bin decoded.txt
```
