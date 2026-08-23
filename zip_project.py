import os
import zipfile

def zip_dir(dir_path, zip_path):
    exclusions = ['node_modules', '.expo', 'venv', '__pycache__', '.git', 'documind-ai-old']
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(dir_path):
            dirs[:] = [d for d in dirs if d not in exclusions]
            for file in files:
                if file.endswith('.zip') or file.endswith('.apk'): continue
                file_path = os.path.join(root, file)
                try:
                    arcname = os.path.relpath(file_path, dir_path)
                    zipf.write(file_path, arcname)
                except Exception as e:
                    print(f"Skipping {file_path}: {e}")

zip_dir('d:/sih/documind-ai', 'd:/sih/documind_frontend.zip')
zip_dir('d:/sih/pdf', 'd:/sih/documind_backend.zip')
print('Done!')
