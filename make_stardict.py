import struct
import os
import argparse
import sys
from functools import cmp_to_key
from datetime import datetime

def stardict_strcmp(s1, s2):
    """
    Implements the sorting algorithm specified in the official StarDict documentation.
    First compares alphabetically (case-insensitive), if equal, then compares original strings (case-sensitive).
    """
    # g_ascii_strcasecmp - case-insensitive comparison
    s1_lower = s1.lower()
    s2_lower = s2.lower()
    
    if s1_lower < s2_lower:
        return -1
    if s1_lower > s2_lower:
        return 1
    
    # strcmp - case-sensitive comparison
    if s1 < s2:
        return -1
    if s1 > s2:
        return 1
        
    return 0

def parse_input_file(input_file):
    """
    Parse the source text file and return entries and synonyms lists.
    """
    print(f"[*] Parsing input file: {input_file}")
    entries = []
    line_num = 0
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            line_num += 1
            line = line.strip()
            if not line or '\t' not in line:
                print(f"    [Warning] Line {line_num} has incorrect format, skipped: {line}")
                continue
            
            parts = line.split('\t', 1)
            word_part = parts[0]
            definition = parts[1].replace('\\n', '\n') # Convert newline characters
            
            words = [w.strip() for w in word_part.split('|') if w.strip()]
            if not words:
                print(f"    [Warning] Line {line_num} has empty word part, skipped: {line}")
                continue

            main_word = words[0]
            synonyms = words[1:]
            
            entries.append({
                'word': main_word,
                'synonyms': synonyms,
                'definition': definition
            })
    print(f"[*] Parsing completed, found {len(entries)} main entries.")
    return entries

def create_stardict(input_file, bookname, author="make_stardict.py script", description=""):
    """
    Main function to generate StarDict dictionary files.
    """
    basename = os.path.splitext(os.path.basename(input_file))[0]
    output_prefix = bookname # Use book name as filename prefix

    # --- 1. Parse source file and prepare data ---
    parsed_entries = parse_input_file(input_file)
    if not parsed_entries:
        print("[!] Input file is empty or has incorrect format, cannot generate dictionary.")
        return
        
    idx_data = []
    syn_data = []
    
    for entry in parsed_entries:
        # Main entry data
        idx_data.append({
            'word': entry['word'],
            'definition': entry['definition']
        })
        # Synonym data
        for syn in entry['synonyms']:
            syn_data.append({
                'synonym': syn,
                'original_word': entry['word']
            })

    # --- 2. Sort data ---
    print("[*] Sorting entries and synonyms...")
    # Use stardict_strcmp to sort main entries
    idx_data.sort(key=lambda x: cmp_to_key(stardict_strcmp)(x['word']))
    # Sort synonyms
    if syn_data:
        syn_data.sort(key=lambda x: cmp_to_key(stardict_strcmp)(x['synonym']))

    # --- 3. Generate .dict file and collect .idx data ---
    print(f"[*] Generating: {output_prefix}.dict")
    dict_file_path = f"{output_prefix}.dict"
    idx_records = []
    current_offset = 0
    
    with open(dict_file_path, 'wb') as f_dict:
        for item in idx_data:
            definition_bytes = item['definition'].encode('utf-8')
            data_size = len(definition_bytes)
            
            # Write to .dict file
            f_dict.write(definition_bytes)
            
            # Record .idx data
            idx_records.append({
                'word': item['word'],
                'offset': current_offset,
                'size': data_size
            })
            
            current_offset += data_size
            
    # --- 4. Generate .idx file ---
    print(f"[*] Generating: {output_prefix}.idx")
    idx_file_path = f"{output_prefix}.idx"
    with open(idx_file_path, 'wb') as f_idx:
        for record in idx_records:
            word_bytes = record['word'].encode('utf-8') + b'\0'
            # Use '!I' for network byte order (big-endian) 32-bit unsigned integer
            offset_bytes = struct.pack('!I', record['offset'])
            size_bytes = struct.pack('!I', record['size'])
            
            f_idx.write(word_bytes)
            f_idx.write(offset_bytes)
            f_idx.write(size_bytes)
            
    # --- 5. Generate .syn file (if synonyms exist) ---
    syn_file_path = f"{output_prefix}.syn"
    if syn_data:
        print(f"[*] Generating: {output_prefix}.syn")
        # Create a mapping from word to its index in the sorted list for quick lookup
        word_to_index = {record['word']: i for i, record in enumerate(idx_records)}
        
        with open(syn_file_path, 'wb') as f_syn:
            for item in syn_data:
                original_word = item['original_word']
                if original_word not in word_to_index:
                    print(f"    [Warning] Synonym '{item['synonym']}' points to main entry '{original_word}' which was not found, skipped.")
                    continue
                
                original_index = word_to_index[original_word]
                
                synonym_bytes = item['synonym'].encode('utf-8') + b'\0'
                index_bytes = struct.pack('!I', original_index)
                
                f_syn.write(synonym_bytes)
                f_syn.write(index_bytes)
    
    # --- 6. Generate .ifo file ---
    print(f"[*] Generating: {output_prefix}.ifo")
    ifo_file_path = f"{output_prefix}.ifo"
    word_count = len(idx_records)
    idx_file_size = os.path.getsize(idx_file_path)
    syn_word_count = len(syn_data)
    
    ifo_content = [
        "StarDict's dict ifo file",
        "version=3.0.0",
        f"bookname={bookname}",
        f"wordcount={word_count}",
        f"idxfilesize={idx_file_size}"
    ]
    if syn_word_count > 0:
        ifo_content.append(f"synwordcount={syn_word_count}")
        
    ifo_content.extend([
        "idxoffsetbits=32",
        f"author={author}",
        f"description={description}",
        f"date={datetime.now().strftime('%Y.%m.%d')}",
        # Use sametypesequence=m for optimization since all definitions are plain text
        "sametypesequence=m" 
    ])
    
    with open(ifo_file_path, 'w', encoding='utf-8') as f_ifo:
        f_ifo.write('\n'.join(ifo_content) + '\n')
        
    print("\n[+] StarDict dictionary generated successfully!")
    print("Generated files:")
    print(f"  - {ifo_file_path}")
    print(f"  - {idx_file_path}")
    print(f"  - {dict_file_path}")
    if os.path.exists(syn_file_path):
        print(f"  - {syn_file_path}")
    print("\nTip: For best performance and compatibility, it is recommended to compress the .dict file using the `dictzip` tool.")
    print("Example: dictzip {output_prefix}.dict")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Generate StarDict dictionary from text file.")
    parser.add_argument("input_file", help="Path to the input text file. Format: 'word1|synonym\tdefinition\\nsecond line definition'")
    parser.add_argument("bookname", help="Dictionary name (Book Name), also used as the base name for output files.")
    parser.add_argument("-a", "--author", default="make_stardict.py", help="Dictionary author information.")
    parser.add_argument("-d", "--description", default="", help="Dictionary description information.")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"[!] Error: Input file '{args.input_file}' does not exist.", file=sys.stderr)
        sys.exit(1)
        
    create_stardict(args.input_file, args.bookname, args.author, args.description)