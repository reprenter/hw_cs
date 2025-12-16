"""
Реализация кода Хэмминга (7,4) для добавления избыточности и исправления ошибок
"""

import sys
import os


class Hamming74:
    @staticmethod
    def encode_4bits(data_bits):
        if len(data_bits) != 4:
            raise ValueError("Должно быть ровно 4 бита данных")
        
        d1, d2, d3, d4 = [int(bit) for bit in data_bits]
        p1 = d1 ^ d2 ^ d4
        p2 = d1 ^ d3 ^ d4
        p4 = d2 ^ d3 ^ d4
        codeword = [p1, p2, d1, p4, d2, d3, d4]
        
        return ''.join(str(bit) for bit in codeword)
    
    @staticmethod
    def calculate_syndrome(codeword):
        if len(codeword) != 7:
            raise ValueError("Кодовое слово должно содержать 7 бит")
        
        bits = [int(bit) for bit in codeword]
        p1, p2, d1, p4, d2, d3, d4 = bits
        
        s1 = p1 ^ d1 ^ d2 ^ d4
        s2 = p2 ^ d1 ^ d3 ^ d4
        s4 = p4 ^ d2 ^ d3 ^ d4
        
        error_position = s4 * 4 + s2 * 2 + s1 * 1
        
        return error_position
    
    @staticmethod
    def correct_error(codeword, error_position):
        if error_position == 0:
            return codeword
        
        if error_position < 1 or error_position > 7:
            return codeword
        
        bits = list(codeword)
        bit_index = error_position - 1
        bits[bit_index] = '1' if bits[bit_index] == '0' else '0'
        
        return ''.join(bits)
    
    @staticmethod
    def decode_7bits(codeword):
        if len(codeword) != 7:
            raise ValueError("Кодовое слово должно содержать 7 бит")
        
        bits = [int(bit) for bit in codeword]
        d1, d2, d3, d4 = bits[2], bits[4], bits[5], bits[6]
        
        return ''.join(str(bit) for bit in [d1, d2, d3, d4])


def encode_file(input_file, output_file):
    with open(input_file, 'rb') as f:
        data = f.read()
    
    bits = ''.join(format(byte, '08b') for byte in data)
    encoded_bits = []
    hamming = Hamming74()
    
    for i in range(0, len(bits), 4):
        chunk = bits[i:i+4]
        if len(chunk) < 4:
            chunk = chunk + '0' * (4 - len(chunk))
        
        encoded_7bits = hamming.encode_4bits(chunk)
        encoded_bits.append(encoded_7bits)
    
    encoded_bit_string = ''.join(encoded_bits)
    padding = 8 - (len(encoded_bit_string) % 8)
    if padding != 8:
        encoded_bit_string = encoded_bit_string + '0' * padding
    
    encoded_bytes = bytearray()
    for i in range(0, len(encoded_bit_string), 8):
        byte = int(encoded_bit_string[i:i+8], 2)
        encoded_bytes.append(byte)
    
    with open(output_file, 'wb') as f:
        f.write(bytes([padding]))
        f.write(len(bits).to_bytes(4, byteorder='big'))
        f.write(bytes(encoded_bytes))
    
    print(f"Кодирование завершено:")
    print(f"  Исходный размер: {len(data)} байт")
    print(f"  Закодированный размер: {len(encoded_bytes)} байт")
    print(f"  Файл сохранен: {output_file}")


def decode_file(encoded_file, output_file, check_errors=True):
    with open(encoded_file, 'rb') as f:
        padding = f.read(1)[0]
        original_length_bytes = f.read(4)
        original_length = int.from_bytes(original_length_bytes, byteorder='big')
        encoded_data = f.read()
    
    encoded_bits = ''.join(format(byte, '08b') for byte in encoded_data)
    if padding != 8:
        encoded_bits = encoded_bits[:-padding]
    
    decoded_bits = []
    hamming = Hamming74()
    errors_found = []
    
    for i in range(0, len(encoded_bits), 7):
        chunk = encoded_bits[i:i+7]
        if len(chunk) < 7:
            break
        
        error_position = hamming.calculate_syndrome(chunk)
        original_chunk = chunk
        if error_position != 0:
            corrected_chunk = hamming.correct_error(chunk, error_position)
            errors_found.append({
                'codeword_index': i // 7,
                'error_position': error_position,
                'original_codeword': original_chunk,
                'corrected_codeword': corrected_chunk,
                'original_bit': original_chunk[error_position - 1],
                'corrected_bit': corrected_chunk[error_position - 1]
            })
            chunk = corrected_chunk
        
        decoded_4bits = hamming.decode_7bits(chunk)
        decoded_bits.append(decoded_4bits)
    
    decoded_bit_string = ''.join(decoded_bits)
    if len(decoded_bit_string) > original_length:
        decoded_bit_string = decoded_bit_string[:original_length]
    
    decoded_bytes = bytearray()
    for i in range(0, len(decoded_bit_string), 8):
        if i + 8 <= len(decoded_bit_string):
            byte = int(decoded_bit_string[i:i+8], 2)
            decoded_bytes.append(byte)
    
    temp_decoded_bits = []
    for i in range(0, len(encoded_bits), 7):
        chunk = encoded_bits[i:i+7]
        if len(chunk) < 7:
            break
        decoded_4bits = hamming.decode_7bits(chunk)
        temp_decoded_bits.append(decoded_4bits)
    
    temp_decoded_string = ''.join(temp_decoded_bits)
    if len(temp_decoded_string) > original_length:
        temp_decoded_string = temp_decoded_string[:original_length]
    
    temp_bytes = bytearray()
    for i in range(0, len(temp_decoded_string), 8):
        if i + 8 <= len(temp_decoded_string):
            byte = int(temp_decoded_string[i:i+8], 2)
            temp_bytes.append(byte)
    
    for error in errors_found:
        codeword_index = error['codeword_index']
        byte_index = codeword_index // 2
        
        if byte_index < len(temp_bytes) and byte_index < len(decoded_bytes):
            original_char = temp_bytes[byte_index]
            corrected_char = decoded_bytes[byte_index]
            
            error['byte_index'] = byte_index
            error['original_char'] = original_char
            error['corrected_char'] = corrected_char
            try:
                error['original_char_repr'] = chr(original_char) if 32 <= original_char < 127 else f"\\x{original_char:02x}"
            except:
                error['original_char_repr'] = f"\\x{original_char:02x}"
            try:
                error['corrected_char_repr'] = chr(corrected_char) if 32 <= corrected_char < 127 else f"\\x{corrected_char:02x}"
            except:
                error['corrected_char_repr'] = f"\\x{corrected_char:02x}"
    
    with open(output_file, 'wb') as f:
        f.write(decoded_bytes)
    
    print(f"Декодирование завершено:")
    print(f"  Декодированный размер: {len(decoded_bytes)} байт")
    
    if errors_found:
        print(f"\nОбнаружено ошибок: {len(errors_found)}")
        for i, error in enumerate(errors_found[:10]):
            print(f"  Ошибка {i+1}:")
            if 'byte_index' in error:
                print(f"    Номер символа (байта): {error['byte_index']}")
                if 'original_char' in error:
                    print(f"    Ошибочный символ: {error['original_char_repr']} (код {error['original_char']})")
                if 'corrected_char' in error:
                    print(f"    Исправленный символ: {error['corrected_char_repr']} (код {error['corrected_char']})")
            print(f"    Номер кодового слова: {error['codeword_index']}")
            print(f"    Позиция ошибочного бита в кодовом слове: {error['error_position']}")
            print(f"    Ошибочный бит: {error['original_bit']}")
            print(f"    Исправленный бит: {error['corrected_bit']}")
            print(f"    Исходное кодовое слово: {error['original_codeword']}")
            print(f"    Исправленное кодовое слово: {error['corrected_codeword']}")
        
        if len(errors_found) > 10:
            print(f"  ... и еще {len(errors_found) - 10} ошибок")
        
        error_file = output_file + ".errors.txt"
        with open(error_file, 'w', encoding='utf-8') as f:
            f.write(f"Всего обнаружено ошибок: {len(errors_found)}\n\n")
            for i, error in enumerate(errors_found):
                f.write(f"Ошибка {i+1}:\n")
                if 'byte_index' in error:
                    f.write(f"  Номер символа (байта): {error['byte_index']}\n")
                    if 'original_char' in error:
                        f.write(f"  Ошибочный символ: {error['original_char_repr']} (код {error['original_char']})\n")
                    if 'corrected_char' in error:
                        f.write(f"  Исправленный символ: {error['corrected_char_repr']} (код {error['corrected_char']})\n")
                f.write(f"  Номер кодового слова: {error['codeword_index']}\n")
                f.write(f"  Позиция ошибочного бита в кодовом слове: {error['error_position']}\n")
                f.write(f"  Ошибочный бит: {error['original_bit']}\n")
                f.write(f"  Исправленный бит: {error['corrected_bit']}\n")
                f.write(f"  Исходное кодовое слово: {error['original_codeword']}\n")
                f.write(f"  Исправленное кодовое слово: {error['corrected_codeword']}\n\n")
        
        print(f"  Информация об ошибках сохранена в: {error_file}")
    else:
        print("  Ошибок не обнаружено")
    
    print(f"  Результат сохранен в: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование:")
        print("  Кодирование: python hamming.py encode <входной_файл> [выходной_файл]")
        print("  Декодирование: python hamming.py decode <закодированный_файл> [выходной_файл]")
        sys.exit(1)
    
    mode = sys.argv[1]
    
    if mode == "encode":
        input_file = sys.argv[2]
        output_file = sys.argv[3] if len(sys.argv) > 3 else "encoded_hamming.bin"
        encode_file(input_file, output_file)
    
    elif mode == "decode":
        if len(sys.argv) < 3:
            print("Ошибка: для декодирования нужен закодированный файл")
            sys.exit(1)
        encoded_file = sys.argv[2]
        output_file = sys.argv[3] if len(sys.argv) > 3 else "decoded.txt"
        decode_file(encoded_file, output_file)
    
    else:
        print(f"Неизвестный режим: {mode}")
        sys.exit(1)

