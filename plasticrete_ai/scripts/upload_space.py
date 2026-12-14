"""Upload the inference backend to a Gradio Space owned by the signed-in user."""

from pathlib import Path

from huggingface_hub import HfApi


def main():
    api = HfApi()
    owner = api.whoami()["name"]
    repo_id = f"{owner}/plasticrete-api"
    repo = api.create_repo(repo_id, repo_type="space", space_sdk="gradio", exist_ok=True)
    print(f"Uploading backend to {repo.url}", flush=True)
    api.upload_folder(
        repo_type="space",
        repo_id=repo_id,
        folder_path=Path(__file__).resolve().parents[1],
        allow_patterns=[
            "README.md", "app.py", "requirements.txt",
            "configs/*.yaml", "deployment/api/*.py", "modules/*.py", "models/*",
            "data/external/*.csv", "data/external/*.json",
            "scripts/prepare_model_files.py", "scripts/export_inference_models.py",
            "scripts/check_prediction.py",
        ],
        ignore_patterns=["*/__pycache__/*", "*/tests/*"],
        commit_message="Deploy PlastiCrete inference API",
    )
    print(f"Space build: {repo.url}")


if __name__ == "__main__":
    main()
