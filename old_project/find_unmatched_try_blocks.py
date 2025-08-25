
#!/usr/bin/env python3
"""
Script to find try blocks without matching except or finally blocks in app.py
"""

def get_indentation_level(line):
    """Get the indentation level of a line (number of spaces)"""
    return len(line) - len(line.lstrip())

def find_unmatched_try_blocks(filename):
    """Find try blocks that don't have matching except or finally blocks"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"❌ Error: {filename} not found")
        return

    unmatched_tries = []
    try_stack = []  # Stack to track nested try blocks: [(line_number, indent_level)]
    
    for line_num, line in enumerate(lines, 1):
        stripped_line = line.strip()
        indent_level = get_indentation_level(line)
        
        # Skip empty lines and comments
        if not stripped_line or stripped_line.startswith('#'):
            continue
            
        # Check for try statement
        if stripped_line.startswith('try:') or stripped_line == 'try:':
            try_stack.append((line_num, indent_level))
            print(f"📍 Found try: at line {line_num}, indent level {indent_level}")
            
        # Check for except or finally at matching indent level
        elif stripped_line.startswith('except') or stripped_line.startswith('finally'):
            if try_stack:
                # Find matching try block at same or higher indent level
                matched = False
                for i in range(len(try_stack) - 1, -1, -1):
                    try_line, try_indent = try_stack[i]
                    if indent_level == try_indent:
                        # Found matching except/finally
                        print(f"✅ Matched try: at line {try_line} with {stripped_line.split(':')[0]} at line {line_num}")
                        try_stack.pop(i)
                        matched = True
                        break
                        
                if not matched:
                    print(f"⚠️  Found {stripped_line.split(':')[0]} at line {line_num} but no matching try block")
        
        # Check for blocks that would close a try without except/finally
        elif (stripped_line.startswith(('def ', 'class ', 'if ', 'elif ', 'else:', 'for ', 'while ', 'with ')) or 
              (indent_level == 0 and stripped_line and not stripped_line.startswith((' ', '\t')))):
            
            # Remove try blocks that are at higher indent levels (they're now closed)
            try_stack = [(line, indent) for line, indent in try_stack if indent <= indent_level]

    # Any remaining try blocks in the stack are unmatched
    if try_stack:
        print(f"\n❌ UNMATCHED TRY BLOCKS FOUND:")
        for try_line, indent_level in try_stack:
            print(f"   Line {try_line}: try block at indent level {indent_level} has no matching except or finally")
            unmatched_tries.append(try_line)
    else:
        print(f"\n✅ All try blocks appear to be properly matched!")
        
    return unmatched_tries

def main():
    print("🔍 Scanning app.py for unmatched try blocks...")
    print("=" * 60)
    
    unmatched = find_unmatched_try_blocks('app.py')
    
    print("=" * 60)
    if unmatched:
        print(f"❌ Found {len(unmatched)} unmatched try block(s):")
        for line_num in unmatched:
            print(f"   • Line {line_num}")
        print(f"\n💡 These try blocks need matching except or finally clauses at the same indentation level.")
    else:
        print("✅ No unmatched try blocks found!")

if __name__ == "__main__":
    main()
