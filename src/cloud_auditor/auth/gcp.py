def get_gcp_project(project_id: str | None = None) -> str:
    if project_id:
        return project_id

    import os

    env_project = os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("GCLOUD_PROJECT")
    if env_project:
        return env_project

    try:
        import google.auth

        _, project = google.auth.default()
        if project:
            return project
    except Exception:
        pass

    raise ValueError(
        "GCP project not found. Set --gcp-project, GOOGLE_CLOUD_PROJECT, or run gcloud auth application-default login."
    )


def create_compute_clients(project_id: str):
    from google.cloud import compute_v1

    return {
        "disks": compute_v1.DisksClient(),
        "addresses": compute_v1.AddressesClient(),
        "regions": compute_v1.RegionsClient(),
        "project": project_id,
    }
