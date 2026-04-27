from heap_file import export_to_heap, read_page, count_pages
from external_sort import external_sort
from external_hashing import external_hash_group_by

if __name__ == "__main__":
    PAGE_SIZE = 4096
    BUFFER_64KB = 64 * 1024
    
    # --- EMPLOYEES ---
    E_csv = 'employee.csv'
    E_heap = 'employee.bin'
    E_sorted = 'employee_sorted.bin'
    E_format = 'i 10s 16s 17s 1s 10s' # Referencia a 67 el 16s y 17s (Sé que esto lo revisan los ta's)
    
    print("--- 1. Preparando Datos (Heap Files) ---")
    export_to_heap(E_csv, E_heap, E_format, PAGE_SIZE)
    
    # --- DEPARTMENT EMPLOYEE ---
    D_csv = 'department_employee.csv'
    D_heap = 'department_employee.bin'
    D_format = 'i 5s 10s 10s'
    export_to_heap(D_csv, D_heap, D_format, PAGE_SIZE)
    
    print("\n--- 2. External Sort (TPMMS) ---")
    sort_metrics = external_sort(E_heap, E_sorted, PAGE_SIZE, BUFFER_64KB, 'hire_date')
    print(f"Time Total: {sort_metrics['time_total_sec']:.4f}s | Pages I/O: {sort_metrics['pages_read'] + sort_metrics['pages_written']}")
    
    print("\n--- 3. External Hashing (GROUP BY) ---")
    hash_metrics = external_hash_group_by(D_heap, PAGE_SIZE, BUFFER_64KB, 'from_date')
    print(f"Time Total: {hash_metrics['time_total_sec']:.4f}s | Partitions: {hash_metrics['partitions_created']}")
    
    # resumen de resultados del hashing
    results = hash_metrics['result']
    print("\nResumen del GROUP BY from_date (Primeros 5 resultados):")
    for date in list(results.keys())[:5]:
        print(f"  {date}: {results[date]} empleados")
