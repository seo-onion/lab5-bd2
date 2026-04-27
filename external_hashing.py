import time
import os
import struct
from heap_file import read_page, write_page, count_pages, write_header, read_header

def partition_data(heap_path: str, page_size: int, buffer_size: int, group_key_idx: int) -> list[str]:
    B = max(2, buffer_size // page_size)
    k = B - 1  # Número de particiones
    total_pages = count_pages(heap_path, page_size)
    
    header = read_header(heap_path)
    record_format = header["record_format"]
    record_size = struct.calcsize(record_format)
    records_per_page = page_size // record_size
    
    partition_paths = [f"part_{i}.bin" for i in range(k)]
    for p in partition_paths:
        write_header(p, page_size, record_format)
    
    # Buffers para las particiones
    partition_buffers = {i: [] for i in range(k)}
    partition_page_ids = {i: 0 for i in range(k)}
    
    pages_read = 0
    pages_written = 0
    
    for p_id in range(total_pages):
        page = read_page(heap_path, p_id, page_size, record_format)
        pages_read += 1
        
        for rec in page:
            key = rec[group_key_idx]
            p_idx = hash(key) % k
            partition_buffers[p_idx].append(rec)
            
            # Si el buffer de la partición llena una página, escribimos a disco
            if len(partition_buffers[p_idx]) == records_per_page:
                write_page(partition_paths[p_idx], partition_page_ids[p_idx], partition_buffers[p_idx], record_format, page_size)
                pages_written += 1
                partition_page_ids[p_idx] += 1
                partition_buffers[p_idx] = []
                
    # Escribir buffers residuales
    for i in range(k):
        if partition_buffers[i]:
            write_page(partition_paths[i], partition_page_ids[i], partition_buffers[i], record_format, page_size)
            pages_written += 1
            
    return partition_paths, pages_read, pages_written

def aggregate_partitions(partition_paths: list[str], page_size: int, group_key_idx: int) -> dict:
    final_aggregation = {}
    pages_read = 0
    
    for path in partition_paths:
        if not os.path.exists(path): continue
        
        header = read_header(path)
        record_format = header["record_format"]
        total_pages = count_pages(path, page_size)
        
        for p_id in range(total_pages):
            page = read_page(path, p_id, page_size, record_format)
            pages_read += 1
            
            for rec in page:
                key = rec[group_key_idx]
                # Limpiar bytes si es necesario para el resultado final
                clean_key = key.decode().strip() if isinstance(key, bytes) else key
                final_aggregation[clean_key] = final_aggregation.get(clean_key, 0) + 1
                
    return final_aggregation, pages_read

def external_hash_group_by(heap_path: str, page_size: int, buffer_size: int, group_key: str) -> dict:
    header = read_header(heap_path)
    if not header: return {}
    record_format = header["record_format"]
    

    # employee_id, department_id, from_date, to_date
    cols = ["employee_id", "department_id", "from_date", "to_date"]
    group_key_idx = cols.index(group_key)
    
    start_total = time.time()
    
    start_p1 = time.time()
    partition_paths, r1, w1 = partition_data(heap_path, page_size, buffer_size, group_key_idx)
    end_p1 = time.time()
    
    start_p2 = time.time()
    aggregation_results, r2 = aggregate_partitions(partition_paths, page_size, group_key_idx)
    end_p2 = time.time()
    
    # Limpieza de particiones temporales (Sin esto a veces se loquea demasiado)
    for path in partition_paths:
        if os.path.exists(path): os.remove(path)
        
    return {
        'result': aggregation_results,
        'partitions_created': len(partition_paths),
        'pages_read': r1 + r2,
        'pages_written': w1,
        'time_phase1_sec': end_p1 - start_p1,
        'time_phase2_sec': end_p2 - start_p2,
        'time_total_sec': time.time() - start_total
    }
