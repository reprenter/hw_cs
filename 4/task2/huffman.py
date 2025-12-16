"""
Реализация кодирования и декодирования по алгоритму Хаффмана
"""

import os
import sys
from collections import Counter
from math import log2
import heapq


class Node:
    def __init__(self, symbol=None, frequency=0, left=None, right=None):
        self.symbol = symbol
        self.frequency = frequency
        self.left = left
        self.right = right
    
    def __lt__(self, other):
        return self.frequency < other.frequency


class Huffman:
    def __init__(self):
        self.codes = {}
        self.reverse_codes = {}
        self.root = None
    
    def calculate_entropy(self, frequencies, total):
        entropy = 0
        for count in frequencies.values():
            if count > 0:
                prob = count / total
                entropy -= prob * log2(prob)
        return entropy
    
    def calculate_redundancy(self, avg_length, entropy):
        return avg_length - entropy
    
    def build_tree(self, frequencies):
        heap = []
        for symbol, count in frequencies.items():
            node = Node(symbol=symbol, frequency=count)
            heapq.heappush(heap, node)
        
        while len(heap) > 1:
            left = heapq.heappop(heap)
            right = heapq.heappop(heap)
            
            merged = Node(
                frequency=left.frequency + right.frequency,
                left=left,
                right=right
            )
            heapq.heappush(heap, merged)
        
        self.root = heap[0] if heap else None
    
    def generate_codes(self, node, code=""):
        if node is None:
            return
        
        if node.symbol is not None:
            self.codes[node.symbol] = code if code else "0"
            return
        
        if node.left:
            self.generate_codes(node.left, code + "0")
        if node.right:
            self.generate_codes(node.right, code + "1")
    
    def encode(self, text):
        frequencies = Counter(text)
        total = len(text)
        
        if len(frequencies) == 1:
            symbol = list(frequencies.keys())[0]
            self.codes = {symbol: "0"}
            self.reverse_codes = {"0": symbol}
            encoded_bits = "0" * total
            entropy = 0
            avg_length = 1
            source_redundancy = 1
            code_redundancy = 1
            return encoded_bits, frequencies, entropy, avg_length, source_redundancy, code_redundancy
        
        self.build_tree(frequencies)
        self.codes = {}
        self.generate_codes(self.root)
        self.reverse_codes = {code: symbol for symbol, code in self.codes.items()}
        encoded_bits = ''.join(self.codes[char] for char in text)
        
        entropy = self.calculate_entropy(frequencies, total)
        avg_length = sum(len(self.codes[symbol]) * (frequencies[symbol] / total) 
                         for symbol in frequencies)
        source_redundancy = self.calculate_redundancy(avg_length, entropy)
        code_redundancy = avg_length - entropy
        
        return encoded_bits, frequencies, entropy, avg_length, source_redundancy, code_redundancy
    
    def decode(self, encoded_bits):
        if not self.root:
            return ""
        
        decoded = []
        current_node = self.root
        
        for bit in encoded_bits:
            if bit == "0":
                current_node = current_node.left
            else:
                current_node = current_node.right
            
            if current_node.symbol is not None:
                decoded.append(current_node.symbol)
                current_node = self.root
        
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
        
        self.root = Node()
        for symbol, code in self.codes.items():
            current = self.root
            for bit in code:
                if bit == "0":
                    if current.left is None:
                        current.left = Node()
                    current = current.left
                else:
                    if current.right is None:
                        current.right = Node()
                    current = current.right
            current.symbol = symbol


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
    
    hf = Huffman()
    encoded_bits, frequencies, entropy, avg_length, source_redundancy, code_redundancy = hf.encode(text)
    hf.save_codes(output_codes_file)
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
    hf = Huffman()
    hf.load_codes(codes_file)
    
    with open(encoded_file, 'rb') as f:
        padding = f.read(1)[0]
        encoded_bytes = f.read()
    
    encoded_bits = bytes_to_bits(encoded_bytes, padding)
    decoded_text = hf.decode(encoded_bits)
    
    with open(output_file, 'w', encoding='windows-1251') as f:
        f.write(decoded_text)
    
    print(f"Декодирование завершено. Результат сохранен в: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование:")
        print("  Кодирование: python huffman.py encode <входной_файл> [коды_файл] [закодированный_файл]")
        print("  Декодирование: python huffman.py decode <закодированный_файл> <коды_файл> [выходной_файл]")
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

