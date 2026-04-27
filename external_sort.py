import heapq
import time
import os
import math
import struct
from heap_file import read_page, write_page, count_pages, write_header, read_header

def generate_runs(heap_path, page_size, buffer_size, record_format, sort_key_idx):
    B = max(1, buffer_size // page_size)
    total_pages = count_pages(heap_path, page_size)
    run_paths = []
    pages_read = 0
    pages_written = 0
    
    record_size = struct.calcsize(record_format)
    records_per_page = page_size // record_size

    for i in range(0, total_pages, B):
        records = []
        for j in range(i, min(i + B, total_pages)):
            records.extend(read_page(heap_path, j, page_size, record_format))
            pages_read += 1
        
        records.sort(key=lambda x: x[sort_key_idx])
        
        run_path = f"run_{len(run_paths)}.bin"
        write_header(run_path, page_size, record_format)
        
        for p_idx in range(math.ceil(len(records) / records_per_page)):
            chunk = records[p_idx * records_per_page : (p_idx + 1) * records_per_page]
            write_page(run_path, p_idx, chunk, record_format, page_size)
            pages_written += 1
            
        run_paths.append(run_path)
    
    return run_paths, pages_read, pages_written

def multiway_merge(run_paths, output_path, page_size, buffer_size, record_format, sort_key_idx):
    B = max(2, buffer_size // page_size)
    record_size = struct.calcsize(record_format)
    records_per_page = page_size // record_size
    
    write_header(output_path, page_size, record_format)
    
    run_states = {i: {"page_id": 0, "records": [], "total_pages": count_pages(path, page_size)} 
                  for i, path in enumerate(run_paths)}
    
    min_heap = []
    pages_read = 0
    pages_written = 0
    
    for i, path in enumerate(run_paths):
        first_page = read_page(path, 0, page_size, record_format)
        pages_read += 1
        if first_page:
            heapq.heappush(min_heap, (first_page[0], i))
            run_states[i]["records"] = first_page[1:]
            run_states[i]["page_id"] = 1

    output_buffer = []
    output_page_id = 0
    
    while min_heap:
        smallest_val, run_idx = heapq.heappop(min_heap)
        output_buffer.append(smallest_val)
        
        if len(output_buffer) == records_per_page:
            write_page(output_path, output_page_id, output_buffer, record_format, page_size)
            pages_written += 1
            output_page_id += 1
            output_buffer = []
            
        if not run_states[run_idx]["records"]:
            if run_states[run_idx]["page_id"] < run_states[run_idx]["total_pages"]:
                new_page = read_page(run_paths[run_idx], run_states[run_idx]["page_id"], page_size, record_format)
                pages_read += 1
                run_states[run_idx]["records"] = new_page
                run_states[run_idx]["page_id"] += 1
        
        if run_states[run_idx]["records"]:
            next_val = run_states[run_idx]["records"].pop(0)
            heapq.heappush(min_heap, (next_val, run_idx))
            
    if output_buffer:
        write_page(output_path, output_page_id, output_buffer, record_format, page_size)
        pages_written += 1
        
    return pages_read, pages_written

def external_sort(heap_path: str, output_path: str, page_size: int, buffer_size: int, sort_key: str) -> dict:
    header = read_header(heap_path)
    if not header: return {}
    record_format = header["record_format"]
    
    # employee: id, birth_date, first_name, last_name, gender, hire_date
    cols = ["id", "birth_date", "first_name", "last_name", "gender", "hire_date"]
    sort_key_idx = cols.index(sort_key)
    
    start_total = time.time()
    

    start_p1 = time.time()
    run_paths, r1, w1 = generate_runs(heap_path, page_size, buffer_size, record_format, sort_key_idx)

    start_p2 = time.time()
    r2, w2 = multiway_merge(run_paths, output_path, page_size, buffer_size, record_format, sort_key_idx)
    end_p2 = time.time()

    for path in run_paths:
        if os.path.exists(path): os.remove(path)
        
    return {
        'runs_generated': len(run_paths),
        'pages_read': r1 + r2,
        'pages_written': w1 + w2,
        'time_phase1_sec': end_p1 - start_p1,
        'time_phase2_sec': end_p2 - start_p2,
        'time_total_sec': time.time() - start_total
    }
