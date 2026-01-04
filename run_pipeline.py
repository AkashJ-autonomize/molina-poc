import argparse
import os
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description="Molina POC Pipeline Runner")
    parser.add_argument('pipeline', choices=['scope', 'page', 'report'], 
                        help="Choose which pipeline to run: 'scope' (Project Scope Analysis), 'page' (Page-Level Extraction), or 'report' (Generate Scope Report)")
    
    args = parser.parse_args()
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    if args.pipeline == 'scope':
        script_path = os.path.join(base_dir, 'project_scope_analysis', 'main.py')
        print(f"🚀 Launching Project Scope Analysis Pipeline...\nScript: {script_path}\n")
        subprocess.run([sys.executable, script_path], check=False)
        
    elif args.pipeline == 'page':
        script_path = os.path.join(base_dir, 'page_extraction', 'main.py')
        print(f"🚀 Launching Page-Level Extraction Pipeline...\nScript: {script_path}\n")
        subprocess.run([sys.executable, script_path], check=False)

    elif args.pipeline == 'report':
        script_path = os.path.join(base_dir, 'project_scope_analysis', 'generate_reports.py')
        print(f"📊 Generating Scope Reports...\nScript: {script_path}\n")
        subprocess.run([sys.executable, script_path], check=False)

if __name__ == "__main__":
    main()
