import os
import base64
import json
import requests

def upload_to_github():
    print("=================================================================")
    print("          GITHUB REPOSITORY CREATOR & CODE UPLOADER              ")
    print("=================================================================")
    print("This script will create a new repository on your GitHub account")
    print("and upload the Sales Dashboard codebase without needing Git installed.")
    print("=================================================================\n")

    # 1. Gather inputs
    username = input("Enter your GitHub username: ").strip()
    if not username:
        print("❌ Username cannot be empty.")
        return

    token = input("Enter your GitHub Personal Access Token (PAT): ").strip()
    if not token:
        print("❌ Token cannot be empty.")
        print("To create one, go to: GitHub > Settings > Developer Settings > Personal Access Tokens > Tokens (classic)")
        print("Ensure you check the 'repo' scope checkbox.")
        return

    repo_name = input("Enter repository name [sales-performance-dashboard]: ").strip()
    if not repo_name:
        repo_name = "sales-performance-dashboard"

    description = "Full-stack Sales Performance Dashboard with Python, Flask, Streamlit, and MySQL."

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    # 2. Create the Repository
    create_url = "https://api.github.com/user/repos"
    payload = {
        "name": repo_name,
        "description": description,
        "private": False,  # Set to True if you want a private repository
        "auto_init": False  # Do not auto-initialize with a README as we upload our own
    }

    print(f"\nCreating repository '{repo_name}' on GitHub...")
    response = requests.post(create_url, headers=headers, json=payload)

    if response.status_code == 201:
        print("✅ Repository created successfully!")
    elif response.status_code == 422:
        print("⚠️ Repository already exists. Checking if we can push to it...")
    else:
        print(f"❌ Failed to create repository. Status Code: {response.status_code}")
        print(response.json())
        return

    # 3. Traverse workspace files to upload
    # Get current working directory as the workspace path
    workspace_path = os.path.dirname(os.path.abspath(__file__))
    
    # Files/folders to ignore during upload
    ignore_dirs = {".git", "__pycache__", "venv", ".venv", "node_modules", ".gemini", ".idea", ".vscode"}
    ignore_files = {"github_uploader.py", ".DS_Store", "sample_sales.csv"} # Skip uploader script and data CSV backup

    files_to_upload = []

    for root, dirs, files in os.walk(workspace_path):
        # Filter directories in-place to avoid traversing ignored ones
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        for file in files:
            if file in ignore_files:
                continue
            
            # Skip python compiled files
            if file.endswith(('.pyc', '.pyo', '.pyd')):
                continue

            full_path = os.path.join(root, file)
            # Create a relative path matching the repo structure (use forward slashes for URLs)
            rel_path = os.path.relpath(full_path, workspace_path).replace("\\", "/")
            files_to_upload.append((full_path, rel_path))

    print(f"\nFound {len(files_to_upload)} files to upload to GitHub.")

    # 4. Upload Files
    for local_path, repo_path in files_to_upload:
        print(f"Uploading {repo_path}...", end="", flush=True)

        # Read file and encode content in base64
        try:
            with open(local_path, "rb") as f:
                content_bytes = f.read()
                base64_content = base64.b64encode(content_bytes).decode("utf-8")
        except Exception as e:
            print(f" ❌ Failed to read file: {e}")
            continue

        # Check if file already exists in repository to get its sha (required for updates)
        content_url = f"https://api.github.com/repos/{username}/{repo_name}/contents/{repo_path}"
        sha = None
        
        check_response = requests.get(content_url, headers=headers)
        if check_response.status_code == 200:
            sha = check_response.json().get("sha")

        # Put file content
        upload_payload = {
            "message": f"Upload {repo_path} via API",
            "content": base64_content,
            "branch": "main"
        }
        if sha:
            upload_payload["sha"] = sha

        put_response = requests.put(content_url, headers=headers, json=upload_payload)

        if put_response.status_code in [200, 201]:
            print(" ✅ Done")
        else:
            print(f" ❌ Failed! Status Code: {put_response.status_code}")
            try:
                print(put_response.json())
            except Exception:
                pass

    repo_url = f"https://github.com/{username}/{repo_name}"
    print("\n=================================================================")
    print("🎉 UPLOAD PROCESS COMPLETE!")
    print(f"Your repository is available at: {repo_url}")
    print("=================================================================")

if __name__ == "__main__":
    upload_to_github()
