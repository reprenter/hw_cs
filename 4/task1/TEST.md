# Тестирование кодирования Шеннона-Фано

## Тестовые файлы

- `test_input.txt` - простой тест с символами A, B, C, D
- `test_simple.txt` - более сложный тест с русским и английским текстом

## Примеры использования

### Кодирование
```bash
python shannon_fano.py encode test_input.txt codes.txt encoded.bin
```

### Декодирование
```bash
python shannon_fano.py decode encoded.bin codes.txt decoded.txt
```
