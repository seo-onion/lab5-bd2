import struct
import os
import csv

def write_header(heap_path: str, page_size: int, record_format: str):
    format_bytes = record_format.encode('utf-8')
    format_len = len(format_bytes)
    header_struct = f"I I {format_len}s"
    header_data = struct.pack(header_struct, page_size, format_len, format_bytes)
    with open(heap_path, 'wb') as f:
        f.write(header_data)
        f.write(b'\x00' * (page_size - len(header_data)))

def read_header(heap_path: str):
    if not os.path.exists(heap_path): return None
    with open(heap_path, 'rb') as f:
        base_data = f.read(8)
        if not base_data: return None
        page_size, format_len = struct.unpack("I I", base_data)
        format_bytes = f.read(format_len)
        record_format = format_bytes.decode('utf-8')
        return {"page_size": page_size, "record_format": record_format}

def export_to_heap(csv_path: str, heap_path: str, record_format: str, page_size: int):
    record_size = struct.calcsize(record_format)
    records_per_page = page_size // record_size
    write_header(heap_path, page_size, record_format)
    
    with open(csv_path, 'r', encoding='utf-8') as f_in, open(heap_path, 'ab') as f_out:
        reader = csv.reader(f_in)
        next(reader)
        current_page_records = []
        formats = record_format.split()
        
        for row in reader:
            processed_row = []
            for i, val in enumerate(row):
                fmt = formats[i]
                if 'i' in fmt:
                    processed_row.append(int(val))
                else:
                    processed_row.append(val.strip().encode('utf-8'))
            
            current_page_records.append(tuple(processed_row))
            if len(current_page_records) == records_per_page:
                page_data = b"".join(struct.pack(record_format, *r) for r in current_page_records)
                f_out.write(page_data + b'\x00' * (page_size - len(page_data)))
                current_page_records = []
        
        if current_page_records:
            page_data = b"".join(struct.pack(record_format, *r) for r in current_page_records)
            f_out.write(page_data + b'\x00' * (page_size - len(page_data)))

def read_page(heap_path: str, page_id: int, page_size: int, record_format: str) -> list[tuple]:
    record_size = struct.calcsize(record_format)
    records_per_page = page_size // record_size
    if not os.path.exists(heap_path): return []
    with open(heap_path, 'rb') as f:
        f.seek((page_id + 1) * page_size)
        page_content = f.read(page_size)
        if len(page_content) < page_size: return []
        records = []
        for i in range(records_per_page):
            offset = i * record_size
            record_data = page_content[offset : offset + record_size]
            if all(b == 0 for b in record_data): break
            records.append(struct.unpack(record_format, record_data))
        return records

def write_page(heap_path: str, page_id: int, records: list[tuple], record_format: str, page_size: int):
    page_data = b"".join(struct.pack(record_format, *r) for r in records)
    full_page = page_data + b'\x00' * (page_size - len(page_data))
    with open(heap_path, 'r+b') as f:
        f.seek((page_id + 1) * page_size)
        f.write(full_page)

def count_pages(heap_path: str, page_size: int) -> int:
    if not os.path.exists(heap_path): return 0
    return (os.path.getsize(heap_path) // page_size) - 1
