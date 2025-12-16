"""
Реализация кодирования и декодирования по алгоритму Шеннона-Фано
"""

import os
import sys
from collections import Counter
from math import log2


class ShannonFano:
    def __init__(self):
        self.codes = {}
        self.reverse_codes = {}
    
    def calculate_entropy(self, frequencies, total):
        entropy = 0
        for count in frequencies.values():
            if count > 0:
                prob = count / total
                entropy -= prob * log2(prob)
        return entropy
    
    def calculate_redundancy(self, avg_length, entropy):
        return avg_length - entropy
    
    def build_tree(self, symbols_probs, code=""):
        if len(symbols_probs) == 1:
            symbol = symbols_probs[0][0]
            self.codes[symbol] = code
            return
        
        symbols_probs = sorted(symbols_probs, key=lambda x: x[1], reverse=True)
        
        total_prob = sum(prob for _, prob in symbols_probs)
        cum_prob = 0
        split_idx = 0
        
        for i, (_, prob) in enumerate(symbols_probs):
            cum_prob += prob
            if cum_prob >= total_prob / 2:
                split_idx = i + 1
                break
        
        if split_idx > 0:
            self.build_tree(symbols_probs[:split_idx], code + "0")
        if split_idx < len(symbols_probs):
            self.build_tree(symbols_probs[split_idx:], code + "1")
    
    def encode(self, text):
        frequencies = Counter(text)
        total = len(text)
        symbols_probs = [(symbol, count / total) for symbol, count in frequencies.items()]
        
        self.codes = {}
        self.build_tree(symbols_probs, "")
        self.reverse_codes = {code: symbol for symbol, code in self.codes.items()}
        encoded_bits = ''.join(self.codes[char] for char in text)
        
        entropy = self.calculate_entropy(frequencies, total)
        avg_length = sum(len(self.codes[symbol]) * (frequencies[symbol] / total) 
                         for symbol in frequencies)
        source_redundancy = self.calculate_redundancy(avg_length, entropy)
        code_redundancy = avg_length - entropy
        
        return encoded_bits, frequencies, entropy, avg_length, source_redundancy, code_redundancy
    
    def decode(self, encoded_bits):
        decoded = []
        current_code = ""
        
        for bit in encoded_bits:
            current_code += bit
            if current_code in self.reverse_codes:
                decoded.append(self.reverse_codes[current_code])
                current_code = ""
        
        return ''.join(decoded)
    
    def save_codes(self, filename):
        with open(filename, 'w', encoding='utf-8') as f:
            for symbol, code in sorted(self.codes.items()):
                if symbol.isprintable():
                    f.write(f"{symbol}: {code}\n")
                else:
                    f.write(f"{repr(symbol)}: {code}\n")
    
    def load_codes(self, filename):
        self.codes = {}
        self.reverse_codes = {}
        
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if ':' in line:
                    parts = line.split(':', 1)
                    symbol_str = parts[0].strip()
                    code = parts[1].strip()
                    
                    if symbol_str.startswith("'") or symbol_str.startswith('"'):
                        symbol = eval(symbol_str)
                    else:
                        symbol = symbol_str
                    
                    self.codes[symbol] = code
                    self.reverse_codes[code] = symbol


def bits_to_bytes(bits):
    padding = 8 - (len(bits) % 8)
    if padding != 8:
        bits = bits + '0' * padding
    
    byte_array = bytearray()
    for i in range(0, len(bits), 8):
        byte = int(bits[i:i+8], 2)
        byte_array.append(byte)
    
    return bytes(byte_array), padding


def bytes_to_bits(byte_data, padding):
    bits = ''.join(format(byte, '08b') for byte in byte_data)
    if padding != 8:
        bits = bits[:-padding]
    return bits


def encode_file(input_file, output_codes_file, output_encoded_file):
    with open(input_file, 'r', encoding='windows-1251') as f:
        text = f.read()
    
    sf = ShannonFano()
    encoded_bits, frequencies, entropy, avg_length, source_redundancy, code_redundancy = sf.encode(text)
    sf.save_codes(output_codes_file)
    encoded_bytes, padding = bits_to_bytes(encoded_bits)
    
    base_name = os.path.splitext(output_encoded_file)[0]
    ext = os.path.splitext(output_encoded_file)[1]
    redundancy_info = f"_source_red_{source_redundancy:.4f}_code_red_{code_redundancy:.4f}"
    final_output_file = base_name + redundancy_info + ext
    
    with open(final_output_file, 'wb') as f:
        f.write(bytes([padding]))
        f.write(encoded_bytes)
    
    print(f"Кодирование завершено:")
    print(f"  Энтропия источника: {entropy:.4f}")
    print(f"  Средняя длина кодового слова: {avg_length:.4f}")
    print(f"  Избыточность источника: {source_redundancy:.4f}")
    print(f"  Избыточность кода: {code_redundancy:.4f}")
    print(f"  Коды сохранены в: {output_codes_file}")
    print(f"  Закодированный файл: {final_output_file}")
    
    return final_output_file


def decode_file(encoded_file, codes_file, output_file):
    sf = ShannonFano()
    sf.load_codes(codes_file)
    
    with open(encoded_file, 'rb') as f:
        padding = f.read(1)[0]
        encoded_bytes = f.read()
    
    encoded_bits = bytes_to_bits(encoded_bytes, padding)
    decoded_text = sf.decode(encoded_bits)
    
    with open(output_file, 'w', encoding='windows-1251') as f:
        f.write(decoded_text)
    
    print(f"Декодирование завершено. Результат сохранен в: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование:")
        print("  Кодирование: python shannon_fano.py encode <входной_файл> [коды_файл] [закодированный_файл]")
        print("  Декодирование: python shannon_fano.py decode <закодированный_файл> <коды_файл> [выходной_файл]")
        sys.exit(1)
    
    mode = sys.argv[1]
    
    if mode == "encode":
        input_file = sys.argv[2]
        codes_file = sys.argv[3] if len(sys.argv) > 3 else "codes.txt"
        encoded_file = sys.argv[4] if len(sys.argv) > 4 else "encoded.bin"
        encode_file(input_file, codes_file, encoded_file)
    
    elif mode == "decode":
        if len(sys.argv) < 4:
            print("Ошибка: для декодирования нужны закодированный файл и файл с кодами")
            sys.exit(1)
        encoded_file = sys.argv[2]
        codes_file = sys.argv[3]
        output_file = sys.argv[4] if len(sys.argv) > 4 else "decoded.txt"
        decode_file(encoded_file, codes_file, output_file)
    
    else:
        print(f"Неизвестный режим: {mode}")
        sys.exit(1)

